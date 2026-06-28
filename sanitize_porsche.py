"""
Sanitizador de Vendas Porsche
=============================
Lê a base bruta de vendas Porsche (.xlsx) e aplica as regras definidas em
schema.md, gerando um novo arquivo tratado. Cada coluna limpa é inserida
logo após a sua coluna fonte; valores impossíveis viram "INVALID".

Uso:
    python sanitize_porsche.py [ENTRADA.xlsx] [SAIDA.xlsx]

Sem argumentos, usa INPUT_PATH e OUTPUT_PATH abaixo.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
INPUT_PATH = Path("porsche_database.xlsx")
OUTPUT_PATH = Path("porsche_database_sanitized.xlsx")
INVALID = "INVALID"


# ---------------------------------------------------------------------------
# Funções auxiliares
# ---------------------------------------------------------------------------
WORDS_TO_NUM = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
    "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90,
    "hundred": 100, "thousand": 1000,
}


def _normalize_text_key(s: str) -> str:
    """Minúsculas, sem acento, sem pontuação - vira uma 'chave' de busca."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[\W_]+", " ", s.lower()).strip()
    s = re.sub(r"\s+", " ", s)
    return s


def _words_to_int(text: str) -> int | None:
    """Converte 'twenty twenty four', 'two thousand twenty one', etc. em inteiro."""
    tokens = re.findall(r"[a-z]+", text.lower())
    if not tokens:
        return None
    if any(t not in WORDS_TO_NUM for t in tokens):
        return None

    # Estilo "twenty twenty four" (pares de dezenas, sem hundred/thousand)
    if all(WORDS_TO_NUM[t] < 100 for t in tokens):
        nums = [WORDS_TO_NUM[t] for t in tokens]
        groups: list[int] = []
        i = 0
        while i < len(nums):
            if i + 1 < len(nums) and nums[i] >= 20 and nums[i] % 10 == 0 and nums[i + 1] < 10:
                groups.append(nums[i] + nums[i + 1])
                i += 2
            else:
                groups.append(nums[i])
                i += 1
        if len(groups) == 2:
            return groups[0] * 100 + groups[1]
        if len(groups) == 1:
            return groups[0]

    # Estilo "two thousand twenty one"
    total = 0
    current = 0
    for t in tokens:
        v = WORDS_TO_NUM[t]
        if v == 100:
            current = max(1, current) * 100
        elif v == 1000:
            current = max(1, current) * 1000
            total += current
            current = 0
        else:
            current += v
    return total + current


def _parse_textual_amount(s: str) -> float | None:
    """Converte valores por extenso: 'eighty two thousand', 'two hundred thousand'."""
    tokens = re.findall(r"[a-z]+", s.lower())
    if not tokens:
        return None
    valid = set(WORDS_TO_NUM) | {"million"}
    if any(t not in valid for t in tokens):
        return None

    total = 0
    current = 0
    for t in tokens:
        if t == "million":
            current = max(1, current) * 1_000_000
            total += current
            current = 0
        elif t == "hundred":
            current = max(1, current) * 100
        elif t == "thousand":
            current = max(1, current) * 1_000
            total += current
            current = 0
        else:
            current += WORDS_TO_NUM[t]
    return float(total + current)


def _parse_numeric(num_str: str) -> float | None:
    """Interpreta números em formato US ou europeu (milhar x decimal)."""
    s = num_str.strip()
    if not s:
        return None

    has_dot = "." in s
    has_comma = "," in s

    if has_dot and has_comma:
        # O último separador é o decimal
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")   # europeu
        else:
            s = s.replace(",", "")                      # US
    elif has_comma:
        last = s.rsplit(",", 1)
        digits_after = re.sub(r"\D", "", last[1])
        if s.count(",") > 1 or len(digits_after) != 2:
            s = s.replace(",", "")                      # milhar
        else:
            s = s.replace(",", ".")                     # decimal
    elif has_dot:
        last = s.rsplit(".", 1)
        digits_after = re.sub(r"\D", "", last[1])
        if s.count(".") > 1 or len(digits_after) != 2:
            s = s.replace(".", "")                      # milhar (europeu)

    try:
        return float(s)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# sale_date -> sale_date_sanitized
# ---------------------------------------------------------------------------
MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def _safe_date(y: int, m: int, d: int) -> str:
    try:
        return dt.date(y, m, d).strftime("%Y-%m-%d")
    except (ValueError, TypeError):
        return INVALID


def sanitize_date(value: Any) -> str:
    if value is None or value == "":
        return INVALID
    if isinstance(value, dt.datetime):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, dt.date):
        return value.strftime("%Y-%m-%d")

    s = str(value).strip()
    if not s:
        return INVALID

    # AAAA-MM-DD / AAAA/MM/DD / AAAA.MM.DD
    m = re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$", s)
    if m:
        return _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))

    # MM/DD/AAAA ou MM-DD-AAAA
    m = re.match(r"^(\d{1,2})[-/](\d{1,2})[-/](\d{4})$", s)
    if m:
        return _safe_date(int(m.group(3)), int(m.group(1)), int(m.group(2)))

    # MM/DD/AA ou MM-DD-AA
    m = re.match(r"^(\d{1,2})[-/](\d{1,2})[-/](\d{2})$", s)
    if m:
        yy = int(m.group(3))
        year = 2000 + yy if yy < 70 else 1900 + yy
        return _safe_date(year, int(m.group(1)), int(m.group(2)))

    # Mês DD, AAAA  /  Mês DDth AAAA
    m = re.match(r"^([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?[,\s]+(\d{4})$", s)
    if m:
        mon_key = m.group(1).lower().rstrip(".")
        if mon_key in MONTHS:
            return _safe_date(int(m.group(3)), MONTHS[mon_key], int(m.group(2)))

    return INVALID


# ---------------------------------------------------------------------------
# porsche_model -> porsche_model_sanitized
# ---------------------------------------------------------------------------
CANONICAL_MODELS = [
    "911 Carrera", "911 Carrera S", "911 Carrera GTS", "911 Turbo", "911 Turbo S",
    "911 GT3", "911 GT3 RS", "911 Dakar", "911 Targa 4", "911 Targa 4S",
    "718 Cayman", "718 Cayman S", "718 Cayman GT4 RS",
    "718 Boxster", "718 Boxster GTS", "718 Spyder RS",
    "Cayenne", "Cayenne S", "Cayenne Coupe", "Cayenne E-Hybrid",
    "Cayenne Turbo", "Cayenne Turbo GT",
    "Macan", "Macan S", "Macan T", "Macan GTS", "Macan Electric",
    "Panamera", "Panamera 4", "Panamera 4S",
    "Panamera Turbo", "Panamera Turbo S", "Panamera 4 E-Hybrid",
    "Taycan", "Taycan 4S", "Taycan GTS",
    "Taycan Turbo", "Taycan Turbo S", "Taycan Cross Turismo",
]
_MODEL_LOOKUP = {m.lower(): m for m in CANONICAL_MODELS}


def _smart_title(s: str) -> str:
    keep_upper = {"GT", "GTS", "RS", "GT3", "GT4", "S", "T", "4", "4S", "USA"}
    out = []
    for p in s.split():
        token = p.upper()
        if token in keep_upper:
            out.append(token)
        elif "-" in p:
            out.append("-".join(seg.capitalize() for seg in p.split("-")))
        else:
            out.append(p.capitalize())
    return " ".join(out)


def sanitize_model(value: Any) -> str:
    if value is None:
        return INVALID
    s = " ".join(str(value).split()).strip()
    if not s:
        return INVALID
    if s.lower() in _MODEL_LOOKUP:
        return _MODEL_LOOKUP[s.lower()]
    return _smart_title(s)


# ---------------------------------------------------------------------------
# model_year -> model_year_sanitized
# ---------------------------------------------------------------------------
def sanitize_year(value: Any) -> str:
    if value is None:
        return INVALID
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        y = int(value)
        return str(y) if 1990 <= y <= 2035 else INVALID

    s = str(value).strip()
    if not s:
        return INVALID

    if re.fullmatch(r"\d{4}", s):
        y = int(s)
        return str(y) if 1990 <= y <= 2035 else INVALID

    # 20-23 / 20 24 / 20.24
    m = re.fullmatch(r"(\d{2})\s*[-\s.]\s*(\d{2})", s)
    if m:
        y = int(m.group(1) + m.group(2))
        return str(y) if 1990 <= y <= 2035 else INVALID

    if re.search(r"[A-Za-z]", s):
        n = _words_to_int(s)
        if n is not None and 1990 <= n <= 2035:
            return str(n)

    return INVALID


# ---------------------------------------------------------------------------
# sale_price -> sale_price_sanitized
# ---------------------------------------------------------------------------
def sanitize_price(value: Any) -> str:
    if value is None or value == "":
        return INVALID
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"{float(value):.2f}"

    s = str(value).strip()
    if not s:
        return INVALID

    cleaned = s.replace("$", " ")
    cleaned = re.sub(r"\b(usd|dollars?)\b", " ", cleaned, flags=re.IGNORECASE).strip()

    # Por extenso (só letras e espaços)
    if re.fullmatch(r"[A-Za-z\s]+", cleaned):
        n = _parse_textual_amount(cleaned)
        return f"{n:.2f}" if n is not None else INVALID

    # Sufixo "k" (mil)
    multiplier = 1.0
    m = re.search(r"([0-9.,]+)\s*k\b", cleaned, flags=re.IGNORECASE)
    if m:
        num_part = m.group(1)
        multiplier = 1000.0
    else:
        m = re.search(r"[0-9.,]+", cleaned)
        if not m:
            return INVALID
        num_part = m.group(0)

    n = _parse_numeric(num_part)
    if n is None:
        return INVALID
    return f"{n * multiplier:.2f}"


# ---------------------------------------------------------------------------
# vehicle_mileage -> vehicle_mileage_sanitized
# ---------------------------------------------------------------------------
def sanitize_mileage(value: Any) -> str:
    if value is None:
        return INVALID
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(int(round(float(value))))

    s = str(value).strip()
    if not s:
        return INVALID

    low = s.lower()
    if low in {"new", "new car", "zero miles", "zero", "0 mi", "0 miles", "0mi"}:
        return "0"

    is_km = bool(re.search(r"\bkm\b", low) or low.startswith("km"))

    # Texto puro (sem dígitos)
    if not re.search(r"\d", s):
        textual = re.sub(r"\b(mi|miles|mile|km|kilometers|kilometres)\b", " ", low).strip()
        n = _parse_textual_amount(textual)
        if n is None:
            return INVALID
        miles = n * (0.621371 if is_km else 1.0)
        return str(int(round(miles)))

    m = re.search(r"[0-9][0-9.,]*", s)
    if not m:
        return INVALID
    n = _parse_numeric(m.group(0))
    if n is None:
        return INVALID
    if is_km:
        n = n * 0.621371
    return str(int(round(n)))


# ---------------------------------------------------------------------------
# payment_method -> payment_method_sanitized
# ---------------------------------------------------------------------------
PAYMENT_LOOKUP = {
    "credit card": "Credit Card", "creditcard": "Credit Card", "credit": "Credit Card",
    "credit card payment": "Credit Card",
    "debit card": "Debit Card", "debitcard": "Debit Card",
    "bank transfer": "Bank Transfer", "banktransfer": "Bank Transfer", "bank": "Bank Transfer",
    "wire transfer": "Wire Transfer", "wiretransfer": "Wire Transfer", "wire": "Wire Transfer",
    "bank wire": "Wire Transfer", "wire bank": "Wire Transfer",
    "financing": "Financing", "finance": "Financing", "financing plan": "Financing",
    "lease": "Lease", "leasing": "Lease", "lease plan": "Lease",
    "cash": "Cash", "cash payment": "Cash",
    "ach": "ACH Payment", "ach payment": "ACH Payment",
    "crypto": "Crypto Payment", "crypto payment": "Crypto Payment",
    "cryptocurrency": "Crypto Payment",
}


def sanitize_payment(value: Any) -> str:
    if value is None:
        return INVALID
    s = str(value).strip()
    if not s:
        return INVALID
    key = _normalize_text_key(s)
    if key in PAYMENT_LOOKUP:
        return PAYMENT_LOOKUP[key]
    return " ".join(w.capitalize() for w in key.split()) or INVALID


# ---------------------------------------------------------------------------
# city -> city_sanitized
# ---------------------------------------------------------------------------
def sanitize_city(value: Any) -> str:
    if value is None:
        return INVALID
    s = " ".join(str(value).split()).strip()
    if not s:
        return INVALID

    out: list[str] = []
    for p in s.split(" "):
        low = p.lower()
        if low in {"st.", "st"}:
            out.append("St.")
        elif low in {"mt.", "mt"}:
            out.append("Mt.")
        elif "-" in p:
            out.append("-".join(seg.capitalize() for seg in p.split("-")))
        else:
            out.append(p.capitalize())
    return " ".join(out)


# ---------------------------------------------------------------------------
# state -> state_sanitized
# ---------------------------------------------------------------------------
US_STATES = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR",
    "california": "CA", "colorado": "CO", "connecticut": "CT", "delaware": "DE",
    "florida": "FL", "georgia": "GA", "hawaii": "HI", "idaho": "ID",
    "illinois": "IL", "indiana": "IN", "iowa": "IA", "kansas": "KS",
    "kentucky": "KY", "louisiana": "LA", "maine": "ME", "maryland": "MD",
    "massachusetts": "MA", "michigan": "MI", "minnesota": "MN",
    "mississippi": "MS", "missouri": "MO", "montana": "MT", "nebraska": "NE",
    "nevada": "NV", "new hampshire": "NH", "new jersey": "NJ",
    "new mexico": "NM", "new york": "NY", "north carolina": "NC",
    "north dakota": "ND", "ohio": "OH", "oklahoma": "OK", "oregon": "OR",
    "pennsylvania": "PA", "rhode island": "RI", "south carolina": "SC",
    "south dakota": "SD", "tennessee": "TN", "texas": "TX", "utah": "UT",
    "vermont": "VT", "virginia": "VA", "washington": "WA",
    "west virginia": "WV", "wisconsin": "WI", "wyoming": "WY",
    "district of columbia": "DC",
}
US_STATE_CODES = set(US_STATES.values())


def sanitize_state(value: Any) -> str:
    if value is None:
        return INVALID
    s = str(value).strip()
    if not s:
        return INVALID
    if s.upper() in US_STATE_CODES:
        return s.upper()
    key = " ".join(s.lower().split())
    if key in US_STATES:
        return US_STATES[key]
    return INVALID


# ---------------------------------------------------------------------------
# delivery_status -> delivery_status_sanitized
# ---------------------------------------------------------------------------
DELIVERY_LOOKUP = {
    "delivered": "Delivered", "deliverd": "Delivered",
    "pending": "Pending",
    "in transit": "In Transit", "intransit": "In Transit",
    "cancelled": "Cancelled", "canceled": "Cancelled",
    "awaiting delivery": "Awaiting Delivery", "awaiting pickup": "Awaiting Pickup",
    "pending approval": "Pending Approval", "pending review": "Pending Review",
    "shipped": "Shipped", "awaiting review": "Awaiting Review",
}


def sanitize_delivery(value: Any) -> str:
    if value is None:
        return INVALID
    s = str(value).strip()
    if not s:
        return INVALID
    key = _normalize_text_key(s)
    if key in DELIVERY_LOOKUP:
        return DELIVERY_LOOKUP[key]
    return " ".join(w.capitalize() for w in key.split()) or INVALID


# ---------------------------------------------------------------------------
# Nomes: customer_name e salesperson
# ---------------------------------------------------------------------------
def sanitize_customer_name(value: Any) -> str:
    if value is None:
        return INVALID
    s = " ".join(str(value).split()).strip()
    if not s:
        return INVALID
    return s.upper()


def build_first_name_map(values: list[Any]) -> dict[str, str]:
    """Pré-varredura da coluna de vendedores.

    Monta primeiro_nome -> nome_completo, mas apenas quando há EXATAMENTE
    um nome completo possível para aquele primeiro nome (caso contrário,
    é ambíguo e fica de fora do mapa).
    """
    first_to_fulls: dict[str, set[str]] = defaultdict(set)
    for v in values:
        if v is None:
            continue
        s = " ".join(str(v).split()).strip()
        parts = s.split(" ")
        if len(parts) >= 2:
            first_to_fulls[parts[0].lower()].add(s)
    return {f: next(iter(fulls)) for f, fulls in first_to_fulls.items() if len(fulls) == 1}


def sanitize_salesperson(value: Any, first_name_map: dict[str, str]) -> str:
    if value is None:
        return INVALID
    s = " ".join(str(value).split()).strip()
    if not s:
        return INVALID
    parts = s.split(" ")
    if len(parts) == 1:  # só primeiro nome
        full = first_name_map.get(parts[0].lower())
        if full is not None:
            return full.upper()
        return parts[0].upper()
    return s.upper()


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------
# (coluna_fonte, coluna_sanitizada ou None, função ou None)
COLUMN_PIPELINE = [
    ("sale_id", None, None),
    ("sale_date", "sale_date_sanitized", sanitize_date),
    ("customer_name", "customer_name_sanitized", sanitize_customer_name),
    ("porsche_model", "porsche_model_sanitized", sanitize_model),
    ("model_year", "model_year_sanitized", sanitize_year),
    ("sale_price", "sale_price_sanitized", sanitize_price),
    ("vehicle_mileage", "vehicle_mileage_sanitized", sanitize_mileage),
    ("payment_method", "payment_method_sanitized", sanitize_payment),
    ("city", "city_sanitized", sanitize_city),
    ("state", "state_sanitized", sanitize_state),
    ("salesperson", "salesperson_sanitized", None),   # tratada à parte (precisa do mapa)
    ("delivery_status", "delivery_status_sanitized", sanitize_delivery),
]


def process_workbook(input_path: Path, output_path: Path) -> dict[str, int]:
    wb_in = load_workbook(input_path, data_only=True)
    ws_in = wb_in.active

    rows = list(ws_in.iter_rows(values_only=True))
    if not rows:
        raise ValueError("Planilha vazia")

    header = [str(h).strip() if h is not None else "" for h in rows[0]]
    name_to_idx = {h: i for i, h in enumerate(header)}

    missing = [c for c, _, _ in COLUMN_PIPELINE if c not in name_to_idx]
    if missing:
        raise ValueError(f"Colunas obrigatórias ausentes: {missing}")

    # Pré-varredura: mapa de primeiro nome -> nome completo (vendedores)
    sp_idx = name_to_idx["salesperson"]
    first_name_map = build_first_name_map([r[sp_idx] for r in rows[1:]])

    wb_out = Workbook()
    ws_out = wb_out.active
    ws_out.title = "Sanitized"

    out_header: list[str] = []
    for src, san_name, _ in COLUMN_PIPELINE:
        out_header.append(src)
        if san_name:
            out_header.append(san_name)
    ws_out.append(out_header)

    # Estilo do cabeçalho
    header_font = Font(bold=True, color="FFFFFF")
    source_fill = PatternFill("solid", fgColor="1F2937")
    sanitized_fill = PatternFill("solid", fgColor="065F46")
    for col_idx, name in enumerate(out_header, start=1):
        cell = ws_out.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = sanitized_fill if name.endswith("_sanitized") else source_fill

    invalid_counts: dict[str, int] = {}

    for r in rows[1:]:
        out_row: list[Any] = []
        for src, san_name, fn in COLUMN_PIPELINE:
            raw = r[name_to_idx[src]]
            out_row.append(raw)
            if san_name:
                if src == "salesperson":
                    clean = sanitize_salesperson(raw, first_name_map)
                else:
                    clean = fn(raw)
                if clean == INVALID:
                    invalid_counts[san_name] = invalid_counts.get(san_name, 0) + 1
                out_row.append(clean)
        ws_out.append(out_row)

    for col_idx in range(1, len(out_header) + 1):
        letter = get_column_letter(col_idx)
        ws_out.column_dimensions[letter].width = max(14, len(out_header[col_idx - 1]) + 2)
    ws_out.freeze_panes = "A2"

    wb_out.save(output_path)
    return invalid_counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sanitiza a base de vendas Porsche.")
    parser.add_argument("input", nargs="?", default=str(INPUT_PATH))
    parser.add_argument("output", nargs="?", default=str(OUTPUT_PATH))
    args = parser.parse_args(argv)

    in_path = Path(args.input)
    out_path = Path(args.output)
    if not in_path.exists():
        print(f"ERRO: arquivo de entrada não encontrado: {in_path}", file=sys.stderr)
        return 1

    stats = process_workbook(in_path, out_path)
    print(f"OK -> {out_path}")
    if stats:
        print("Contagem de INVALID por coluna sanitizada:")
        for k, v in sorted(stats.items()):
            print(f"  {k}: {v}")
    else:
        print("Nenhum valor INVALID gerado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
