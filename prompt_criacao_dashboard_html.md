# Prompts de criação do dashboard

Este arquivo documenta a evolução do prompt usado para gerar o dashboard no ChatGPT (recurso Canvas): a **versão inicial**, baseada no prompt utilizado pelo professor no curso, e a **versão refinada (final)**, desenvolvida neste projeto em conjunto com o Claude / Cowork.

---

## 1. Prompt inicial

> Baseado no prompt utilizado pelo professor no curso.

Utilizando o recurso canvas, renderize uma dashboard em html interativa a partir do arquivo enviado (abra a lousa lateral para eu solicitar as melhorias enquanto vejo o "preview").

### Filtros
- Porsche model
- Model yeas
- City
- Payment Method

### Perguntas de negócios e KPI's
- Quais os principais modelos vendido por cidade
- Qual o ano de modelo de carro mais saiu em um período
- Quero insights de carros populares de vendas com base nos dados em cada cidade

### UI/UX
- Se baseie no site oficial da Porsche Brasil (https://www.porsche.com/brazil/pt/) e tenha um ar elegante e refinado.

---

## 2. Prompt refinado (versão final)

> Refinado neste projeto, em conjunto com o Claude / Cowork.

Utilizando o recurso canvas, renderize uma dashboard em HTML interativa a partir do arquivo enviado. Abra a lousa lateral (preview) para eu solicitar melhorias enquanto vejo o resultado renderizando em tempo real.

### Dados (importante)
- Use SEMPRE as colunas tratadas, com sufixo "_sanitized" (ignore as colunas cruas).
- Tipos: sale_price_sanitized é número em dólares (USD); sale_date_sanitized é data ISO AAAA-MM-DD; vehicle_mileage_sanitized é inteiro (milhas); model_year_sanitized é o ano do carro (4 dígitos).
- Qualquer valor igual a "INVALID" deve ser excluído dos cálculos e gráficos daquela métrica (ex.: vendas sem data válida não entram nos gráficos por período).
- Exiba valores monetários em USD (US$). Não converta para real.

### Filtros (atualizam TODOS os gráficos e KPIs — cross-filtering, com botão "Limpar filtros")
- Porsche model
- Model year
- City
- State
- Payment method
- Período (intervalo de datas de venda)

### KPIs (cartões no topo)
- Receita total (US$)
- Unidades vendidas
- Ticket médio (US$)
- % de vendas eletrificadas (modelos Taycan, E-Hybrid, Electric)
- Taxa de cancelamento (delivery_status = Cancelled)

### Perguntas de negócio (gráficos)
- Receita e unidades ao longo do tempo (por mês) — identificar sazonalidade.
- Principais modelos mais vendidos — geral e por estado (a base tem ~79 cidades para 100 vendas, então agregue por estado ou mostre apenas o Top 10 cidades, para evitar gráficos vazios).
- Quais anos de modelo (model year) mais venderam no período selecionado.
- Mix de forma de pagamento (financiado vs. à vista vs. demais) — visão de fluxo de caixa.
- Ticket médio por linha de modelo (911, 718, Cayenne, Macan, Panamera, Taycan).
- Novos vs. usados (milhagem = 0 vs. > 0).
- Ranking de vendedores por receita.
- Insights de carros populares por cidade/estado com base nos dados.

### UI/UX
- Inspire-se no site oficial da Porsche Brasil (https://www.porsche.com/brazil/pt/): ar elegante, refinado e minimalista.
- Paleta: preto, branco e tons de cinza, com o vermelho Porsche "Guards Red" (#D5001C) como cor de destaque.
- Tipografia sóbria, bastante espaço em branco, cantos suaves.
- Layout responsivo (desktop e mobile).
- Gráficos com tooltips ao passar o mouse e, quando um filtro deixar um gráfico sem dados, mostrar um estado vazio elegante em vez de quebrar.
