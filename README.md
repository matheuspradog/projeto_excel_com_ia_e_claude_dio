# 🏁 Análise e Sanitização de Vendas Porsche

Projeto prático de **tratamento de dados com IA** e construção de um **dashboard executivo interativo**, a partir de uma base bruta de vendas de carros Porsche cheia de inconsistências propositais.

O fluxo cobre as três etapas de um pipeline de dados real: **especificar as regras de limpeza** (`schema.md`), **aplicá-las com um agente em Python** (`sanitize_porsche.py`) e **visualizar os resultados** em um dashboard web (`porsche_sales_dashboard_final.html`).

---

## 📌 Sobre o projeto

A base original (`porsche_database.xlsx`) contém **100 registros de vendas** e **12 colunas**, com problemas típicos de dados sujos do mundo real, introduzidos de propósito:

- Datas em formatos variados e datas impossíveis (ex.: `2024-02-30`, `April 31st, 2024`)
- Preços em padrões diferentes — americano e europeu (`$153,200.50` vs `$89.750,00`), com sufixos (`$121k`) e por extenso (`eighty two thousand`)
- Anos de modelo escritos por extenso (`twenty twenty four`) ou abreviados (`20-23`)
- Quilometragem misturando milhas e km, texto e números (`KM 18,900`, `twelve thousand miles`, `new`)
- Capitalização inconsistente em cidades, estados, pagamentos e vendedores
- Erros de digitação e pontuação (`DELIVERD`, `delivered!!!`)

O objetivo é transformar esse caos em uma base limpa, padronizada e confiável, **sem inventar valores** — o que não pode ser interpretado com segurança é marcado como `INVALID`.

---

## 📂 Estrutura dos arquivos

```
Projeto - Excel com IA e Claude/
├── porsche_database.xlsx                 # Base bruta (entrada)
├── schema.md                             # Especificação das regras de limpeza
├── sanitize_porsche.py                   # Agente Python que aplica o schema
├── porsche_database_sanitized.xlsx       # Base tratada (saída do agente)
├── porsche_dados_tratados.json           # Dados tratados em JSON (fonte do dashboard)
├── porsche_sales_dashboard_final.html    # Dashboard executivo interativo
├── porsche-911-hero.jpg                  # Imagem do cabeçalho do dashboard
├── prompt_criacao_dashboard_html.md      # Prompts (inicial e refinado) do dashboard
├── schema-referencia-curso.md            # Material de referência do curso
└── README.md                             # Este arquivo
```

---

## ⚙️ Como funciona

### Etapa 1 — `schema.md`: a especificação

O `schema.md` é o coração do projeto: um documento que descreve, em linguagem clara e independente de tecnologia, **o que** cada coluna deve receber de tratamento. Ele define as convenções gerais (coluna limpa ao lado da original, sufixo `_sanitized`, marcador `INVALID`) e as regras específicas de cada campo.

A ideia é que a especificação venha **antes** do código: com o schema bem escrito, o agente pode ser gerado e validado a partir dele.

### Etapa 2 — `sanitize_porsche.py`: o agente

O script lê a base bruta, aplica todas as regras do `schema.md` e gera um novo arquivo tratado. Para cada coluna tratada, uma nova coluna `_sanitized` é inserida **logo ao lado da original**, permitindo comparar o valor cru com o valor limpo.

Destaques da lógica:

- **Datas** → padronizadas para ISO `AAAA-MM-DD`; datas impossíveis viram `INVALID`.
- **Preços** → número com 2 casas decimais, interpretando os padrões US e europeu, sufixo `k` e valores por extenso.
- **Quilometragem** → inteiro em milhas, convertendo km (1 km = 0,621371 milha) e texto; carro novo = 0.
- **Modelos / pagamentos / estados / entrega** → comparados com listas oficiais e padronizados.
- **Nomes** → cliente e vendedor em MAIÚSCULAS; vendedor com apenas o primeiro nome é completado com o sobrenome quando há correspondência única na base (ex.: `kevin` → `KEVIN BROWN`).

### Etapa 3 — `porsche_sales_dashboard_final.html`: o dashboard

Visualização executiva interativa construída sobre os dados tratados, com identidade visual inspirada na Porsche (preto, branco, cinza e o vermelho *Guards Red* `#D5001C`).

Recursos:

- **Filtros com cross-filtering**: modelo, ano de modelo, estado, forma de pagamento e período.
- **KPIs**: receita total, unidades vendidas, ticket médio e taxa de cancelamento.
- **Gráficos**: receita e unidades por trimestre, modelos mais vendidos, vendas por ano de modelo, mix de pagamento, novos vs. usados, ticket médio por linha, estados com maior receita e ranking de vendedores por receita.
- **Insights executivos** em cards rotativos.
- Layout **responsivo** (desktop e celular).

---

## 🧭 Como o projeto foi construído

- **`schema.md`** — escrevi a especificação do zero com o apoio de um assistente de IA (Claude / Cowork), tendo como referência o material disponibilizado no curso. Em vez de simplesmente copiar, refiz cada regra entendendo o porquê e adaptando ao meu projeto — por exemplo, incluí o tratamento dos nomes de cliente e vendedor, que não estava no material original.
- **Agente Python** — a partir do `schema.md`, gerei o `sanitize_porsche.py`, que aplica as regras e produz a base tratada.
- **Por que tratar pela especificação (schema → Python)?** Optei conscientemente por esse caminho porque ele **também entrega o código Python**, assim como é feito no curso.
- **Abordagem alternativa (não publicada aqui).** O mesmo tratamento pode ser feito de forma mais direta e simples, pedindo a uma IA para limpar a planilha diretamente no Excel — cheguei ao **mesmo resultado** por esse caminho. Porém, essa via **não gera o código Python**; por isso, escolhi não incluí-la neste projeto publicado.
- **Dashboard** — criado no **ChatGPT (recurso Canvas)**. O **prompt inicial** teve como base o prompt utilizado pelo professor no curso; a partir dele, **refinei o prompt aqui, em conjunto com o Claude / Cowork**, e o dashboard passou por várias rodadas de ajuste. A **versão final** também foi concluída com o auxílio do Claude / Cowork (correções dos dados, do gráfico por trimestre, da imagem do cabeçalho e da responsividade). As duas versões do prompt estão documentadas em `prompt_criacao_dashboard_html.md`.
- **`porsche_dados_tratados.json` (por que existe)** — ao gerar o dashboard, o ChatGPT acabou recriando por conta própria uma base aproximada e **incorreta** (por exemplo, concentrando todas as vendas em um único ano). Para resolver, exportei os dados reais já tratados para este arquivo JSON e o forneci ao ChatGPT, garantindo que o dashboard passasse a usar exatamente os números da base tratada.

---

## 📊 Destaques dos dados (após tratamento)

| Métrica | Valor |
| --- | --- |
| Vendas | 100 |
| Receita total | US$ 12.827.800 |
| Ticket médio | US$ 128.278 |
| Faixa de preço | US$ 58.900 – US$ 286.500 |
| Datas inválidas detectadas | 24 |
| Modelos eletrificados (Taycan / E-Hybrid / Electric) | 26% |
| Estados com mais vendas | CA (16), TX (14), AZ (7) |

---

## ▶️ Como executar

### Pré-requisitos

- Python 3.10 ou superior
- Biblioteca `openpyxl`

```bash
pip install openpyxl
```

### Rodar o agente de sanitização

Na pasta do projeto, com a base bruta presente:

```bash
python sanitize_porsche.py
```

Isso lê `porsche_database.xlsx` e gera `porsche_database_sanitized.xlsx`, exibindo no terminal a contagem de valores `INVALID` por coluna.

Também é possível indicar entrada e saída manualmente:

```bash
python sanitize_porsche.py porsche_database.xlsx porsche_database_sanitized.xlsx
```

### Abrir o dashboard

Basta abrir o `porsche_sales_dashboard_final.html` em qualquer navegador. A imagem do cabeçalho (`porsche-911-hero.jpg`) deve estar na **mesma pasta** do HTML.

> Observação: no GitHub, abrir o `.html` mostra apenas o código. Para ver o dashboard renderizado, baixe a pasta e abra no navegador, ou publique o repositório com o **GitHub Pages**.

---

## 🛠️ Tecnologias utilizadas

- **Python** + **openpyxl** — leitura, tratamento e geração das planilhas
- **HTML, CSS e JavaScript** — dashboard interativo (gráficos em SVG, sem dependências externas)
- **IA** — uso de assistentes de IA (Claude / Cowork e ChatGPT Canvas) para apoiar a escrita da especificação, do agente e do dashboard

---

## 🎓 Créditos

Projeto desenvolvido por **Matheus Prado** como projeto prático do curso **Excel com IA e Claude Code**, da **Santander Open Academy** em parceria com a **DIO**.

Ao longo de **todo o projeto**, contei com o **Claude (Cowork)** como assistente nas seguintes etapas:

- Escrita e refinamento do `schema.md` (especificação das regras de limpeza)
- Geração e validação do agente de tratamento em Python (`sanitize_porsche.py`)
- Tratamento da base bruta e geração da planilha sanitizada
- Análise dos dados e verificação dos resultados contra a base real
- Refinamento do prompt de criação do dashboard
- Refinamento do dashboard (correção dos dados, gráficos, imagem do cabeçalho e responsividade)
- Padronização e organização dos arquivos do projeto
- Redação e refinamento deste README
- Apoio à publicação no GitHub
