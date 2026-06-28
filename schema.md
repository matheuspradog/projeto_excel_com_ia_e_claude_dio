# Schema de Sanitização - Vendas Porsche

## Objetivo

Este documento define as regras para limpar e padronizar a base bruta de vendas de carros Porsche ('porsche_database.xlsx'). A base contém inconsistências propositais: formatos de data variados, preços em padrões diferentes (Us e Europeu), anos escritos por extenso, unidades de milhagem misturadas (milhas e km), capitalização inconsistente e erros de digitação.

A partir dessas regras, um script lê o arquivo cru e gera uma versão tratada, onde cada coluna limpa é adicionada ao lado da coluna original.

## A base de dados

- **Linhas:** 100 registros de vendas (+ 1 linha de cabeçalho)
- **Colunas:** 12 no total
- **Cada linha** representa uma venda de um veículo Porsche, com dados do cliente, carro, do pagamento e da entrega.

## Regras gerais de saída

Estas convenções valem para todas as colunas tratadas:

1. **Arquivo de saída separado.** O processo lê a base bruta e gera um novo arquivo ('porsche_database_sanitized.xlsx'), sem alterar o original.

2. **Coluna limpa ao lado da original.** Para cada coluna que recebe tratamento, uma nova coluna é inserida logo após a coluna fonte. A original é mantida, para permitir comparação entre o valor cru e o valor limpo.

3. **Nomenclatura.** A coluna limpa usa o nome da fonte em formato legível seguido de '_sanitized' (ex.: 'sale_date' gera 'sale_date_sanitized').

4. **Marcador 'INVALID'.** Quando um valor não pode ser interpretado ou é impossível (ex.: data 2024-02-30', ano fora da faixa válida), a coluna limpa recebe o texto 'INVALID' em vez de um valor inventado.

## Colunas sem tratamento

Esta coluna é copiada para a saída sem alterações:

- 'sale_id' - identificador numérico da venda

## Tratamento de nomes (cliente e vendedor)

Aplica-se às colunas `customer_name` e `salesperson`. Cada uma gera uma coluna limpa ao lado (`customer_name_sanitized` e `salesperson_sanitized`).

Regras comuns às duas colunas:

- Remover espaços extras (duplicados ou nas pontas).
- Converter o nome inteiro para MAIÚSCULAS, preservando hífens (ex.: `SOPHIA Miller` → `SOPHIA MILLER`; `Daniel-Jones` → `DANIEL-JONES`).

Regra adicional apenas para `salesperson`:

- Quando o valor tem só o primeiro nome (um único termo), procurar na própria coluna por nomes completos (primeiro + sobrenome) com o mesmo primeiro nome:
- Se existir exatamente um nome completo correspondente, usar o nome completo (ex.: `kevin` → `KEVIN BROWN`; `jessica` → `JESSICA WHITE`; `monica` → `MONICA GREEN`).
- Se não existir nenhum, manter só o primeiro nome em maiúsculas (ex.: `natalie` → `NATALIE`).
- Se houver mais de um sobrenome possível (ambíguo), manter só o primeiro nome em maiúsculas, por não haver como decidir com segurança.

## Regras por coluna

Cada coluna abaixo recebe tratamento e gera uma coluna `..._sanitized` ao lado da original.

### sale_date → sale_date_sanitized

Padroniza qualquer data para o formato ISO `AAAA-MM-DD`.

Formatos de entrada aceitos:

- Data já reconhecida pelo Excel como data.
- `AAAA-MM-DD`, `AAAA/MM/DD`, `AAAA.MM.DD`
- `MM/DD/AAAA` e `MM-DD-AAAA` (padrão EUA, mês primeiro).
- `MM/DD/AA` (ano de 2 dígitos): 00–69 vira 20xx; 70–99 vira 19xx.
- Texto por extenso: `Mês DD, AAAA` e variações (`April 31st, 2024`, `Dec 25th 2024`, `September 17, 2024`).

Datas impossíveis (dia ou mês inexistentes, como `2024-02-30`, `2024/15/07`, `February 29th, 2025`) recebem `INVALID`.

### porsche_model → porsche_model_sanitized

Compara o valor (ignorando maiúsculas/minúsculas e espaços extras) com a lista oficial de modelos. Havendo correspondência, usa a forma canônica da lista. Se não estiver na lista, aplica "title case" preservando siglas (GT3, GT4, GTS, RS, S, T, 4S) e termos como E-Hybrid (ex.: `911 Carrera Cabriolet`, que não é canônico, é mantido com essa formatação).

Modelos canônicos:

- **911:** 911 Carrera, 911 Carrera S, 911 Carrera GTS, 911 Turbo, 911 Turbo S, 911 GT3, 911 GT3 RS, 911 Dakar, 911 Targa 4, 911 Targa 4S
- **718:** 718 Cayman, 718 Cayman S, 718 Cayman GT4 RS, 718 Boxster, 718 Boxster GTS, 718 Spyder RS
- **Cayenne:** Cayenne, Cayenne S, Cayenne Coupe, Cayenne E-Hybrid, Cayenne Turbo, Cayenne Turbo GT
- **Macan:** Macan, Macan S, Macan T, Macan GTS, Macan Electric
- **Panamera:** Panamera, Panamera 4, Panamera 4S, Panamera Turbo, Panamera Turbo S, Panamera 4 E-Hybrid
- **Taycan:** Taycan, Taycan 4S, Taycan GTS, Taycan Turbo, Taycan Turbo S, Taycan Cross Turismo

### model_year → model_year_sanitized

Padroniza o ano para 4 dígitos. São válidos apenas anos entre 1990 e 2035.

Formatos de entrada aceitos:

- Número de 4 dígitos (ex.: `2024`).
- Dois pares separados por traço, espaço ou ponto: `20-23`, `20 24`, `20.24` viram 2023, 2024.
- Por extenso em inglês: `twenty twenty four` vira 2024; `two thousand twenty one` vira 2021.

Anos fora da faixa 1990–2035 ou não interpretáveis recebem `INVALID`.

### sale_price → sale_price_sanitized

Converte qualquer preço para um número com 2 casas decimais (ex.: `79500.00`), em dólares.

Passos:

- Remover símbolos e palavras: `$`, `USD`, `dollars`.
- Sufixo `k` multiplica por mil (`$121k` vira `121000.00`).
- Preço por extenso em inglês é convertido (`eighty two thousand` vira `82000.00`).
- Separadores de milhar e decimal são interpretados por contexto (US e europeu):
- Ponto e vírgula juntos: o último separador é o decimal (`$153,200.50` = 153200.50; `$89.750,00` = 89750.00).
- Só vírgula: se houver mais de uma, ou os dígitos após a última não forem exatamente 2, é separador de milhar (`95,000` = 95000); senão, é decimal.
- Só ponto: mesma lógica (`USD 112.750` = 112750; `66.750` = 66750).

Valores não interpretáveis recebem `INVALID`.

### vehicle_mileage → vehicle_mileage_sanitized

Converte a quilometragem para um número inteiro de **milhas**.

Regras:

- Carro novo (`new`, `new car`, `zero`, `zero miles`, `0 mi`) vira `0`.
- Valores em **km** (`KM 18,900`) são convertidos para milhas (1 km = 0,621371 milha).
- A parte numérica usa a mesma lógica de milhar/decimal do preço; unidades e rótulos (`mi`, `miles`, `Miles:`) são ignorados.
- Texto por extenso (`twelve thousand miles`) é convertido.
- O resultado é arredondado para inteiro.

Valores não interpretáveis recebem `INVALID`.

### payment_method → payment_method_sanitized

Padroniza a forma de pagamento para um conjunto fixo de categorias, ignorando maiúsculas/minúsculas, pontuação e espaços (`bank-transfer`, `bank_transfer`, `Bank Transfer` viram `Bank Transfer`).

Categorias oficiais: Credit Card, Debit Card, Bank Transfer, Wire Transfer, Financing, Lease, Cash, ACH Payment, Crypto Payment.

Exemplos de mapeamento:

- `credit`, `Credit card`, `CreditCard`, `credit card payment` → Credit Card
- `wire`, `bank wire`, `WireTransfer`, `wire-transfer` → Wire Transfer
- `finance`, `Financing plan` → Financing
- `Leasing`, `lease plan` → Lease
- `crypto`, `crypto payment` → Crypto Payment

Valores fora da lista são mantidos em formato título; vazios recebem `INVALID`.

### city → city_sanitized

Padroniza o nome da cidade em formato título (primeira letra de cada palavra em maiúscula): `boston` vira `Boston`; `new york` vira `New York`.

- Abreviações `St.` e `Mt.` são preservadas com ponto e maiúscula (`St. Louis`).
- Nomes com hífen têm cada parte capitalizada.

Vazios recebem `INVALID`.

### state → state_sanitized

Padroniza o estado para a sigla oficial de 2 letras dos EUA.

- Se já vier como sigla válida (`ca`, `FL`), apenas converte para maiúsculas.
- Se vier o nome por extenso (`California`, `new york`), converte para a sigla (`CA`, `NY`).
- Qualquer valor que não corresponda a um estado dos EUA recebe `INVALID`.

### delivery_status → delivery_status_sanitized

Padroniza o status para um conjunto fixo de categorias, ignorando maiúsculas/minúsculas, pontuação e espaços extras, e corrigindo erros de digitação comuns.

Categorias: Delivered, Pending, In Transit, Cancelled, Shipped, Awaiting Delivery, Awaiting Pickup, Awaiting Review, Pending Approval, Pending Review.

Exemplos de mapeamento:

- `delivered`, `DELIVERED`, `DELIVERD` (erro), `delivered!!!`, `delivered.` → Delivered
- `cancelled`, `canceled` → Cancelled
- `in transit`, `in-transit`, `IN TRANSIT` → In Transit
- `pending!!`, `pending` → Pending

Vazios recebem `INVALID`.

## Resumo do pipeline

A tabela lista todas as colunas, na ordem em que aparecem no arquivo de saída. Cada coluna tratada é seguida pela sua versão `_sanitized`.

| Coluna fonte | Coluna sanitizada | Tratamento (resumo) |
| --- | --- | --- |
| `sale_id` | — | Sem tratamento (copiada) |
| `sale_date` | `sale_date_sanitized` | Data para formato ISO `AAAA-MM-DD`; impossíveis viram `INVALID` |
| `customer_name` | `customer_name_sanitized` | Nome em MAIÚSCULAS |
| `porsche_model` | `porsche_model_sanitized` | Casa com a lista oficial; desconhecidos em title case |
| `model_year` | `model_year_sanitized` | Ano de 4 dígitos (faixa 1990–2035) |
| `sale_price` | `sale_price_sanitized` | Número com 2 decimais; trata US/europeu, `k` e por extenso |
| `vehicle_mileage` | `vehicle_mileage_sanitized` | Inteiro em milhas; converte km e texto; novo = 0 |
| `payment_method` | `payment_method_sanitized` | Uma das 9 categorias oficiais |
| `city` | `city_sanitized` | Cidade em formato título |
| `state` | `state_sanitized` | Sigla de 2 letras; inválidos viram `INVALID` |
| `salesperson` | `salesperson_sanitized` | Nome em MAIÚSCULAS; primeiro nome solto vira nome completo quando há correspondência única |
| `delivery_status` | `delivery_status_sanitized` | Uma das 10 categorias oficiais |