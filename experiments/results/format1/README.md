# JSON, TCF e o protótipo quick

[Python puro](python.json) · [Cython opcional](cython.json) · [Programa](../../../scripts/bench_perf/profiles.py) · [Amostragem](../../../scripts/bench_perf/shaped_cases.py)

Mesmo lote de registros em cada coluna da comparação. Cada célula traz **bytes UTF-8 · escrita / leitura em ms**.
Tempos medianos de cinco chamadas quentes com a wheel universal em Python 3.13.13 no Windows.
O comparativo com Cython usa o mesmo computador e entradas. Os arquivos resultantes têm hashes idênticos entre implementações.

| Fonte | Registros × campos | JSON compacto | quick experimental | TCF padrão |
|---|---:|---:|---:|---:|
| adult-census | 100 × 15 | 31338 · 0.55 / 0.46 | 9064 · 1.56 / 4.41 | 3101 · 19.09 / 4.39 |
| adult-census | 1000 × 15 | 312823 · 5.11 / 4.12 | 83162 · 17.92 / 37.39 | 21516 · 143.43 / 29.00 |
| ibge-municipios | 100 × 8 | 18819 · 0.34 / 0.27 | 7733 · 0.34 / 0.71 | 5064 · 39.17 / 3.76 |
| ibge-municipios | 1000 × 8 | 189864 · 2.98 / 2.67 | 54315 · 3.24 / 5.88 | 31250 · 675.09 / 23.97 |
| wine-quality | 100 × 13 | 24790 · 0.81 / 0.61 | 6076 · 1.25 / 4.57 | 4341 · 70.82 / 7.79 |
| wine-quality | 1000 × 13 | 247763 · 8.18 / 5.97 | 58504 · 12.61 / 40.48 | 25641 · 628.01 / 70.58 |
| beijing-pm25 | 100 × 13 | 14186 · 0.49 / 0.49 | 5403 · 1.39 / 4.96 | 3900 · 31.46 / 7.14 |
| beijing-pm25 | 1000 × 13 | 141873 · 4.83 / 4.80 | 51171 · 12.31 / 44.39 | 24288 · 185.23 / 50.76 |
| online-retail | 100 × 8 | 19842 · 0.47 / 0.28 | 9059 · 0.85 / 1.95 | 6862 · 68.25 / 5.27 |
| online-retail | 1000 × 8 | 199613 · 3.82 / 2.67 | 78389 · 16.55 / 28.01 | 47869 · 5567.77 / 28.87 |
| tpch-sf001 | 100 × 9 | 25081 · 0.50 / 0.30 | 11136 · 0.54 / 1.97 | 8610 · 101.30 / 5.20 |
| tpch-sf001 | 1000 × 9 | 249334 · 4.16 / 3.03 | 108138 · 4.87 / 16.50 | 78158 · 1972.75 / 50.02 |

## Leitura dos resultados

As seis tabelas de 1.000 registros somam 1.341.270 bytes em JSON compacto, 433.679 em quick e 228.722 em TCF.
A redução é `1 − soma(bytes do perfil) / soma(bytes JSON)`. A referência repete chaves por registro.
Como controle, a mesma lista foi transposta para um objeto JSON de colunas e reconstruída
com as mesmas chaves, ordem e tipos. Os seis objetos somam 559.173 bytes, redução de 58,3%
apenas com a mudança de forma. Sobre essa nova base, quick economiza 22,4% e TCF 59,1%.
São razões com denominadores diferentes. Os percentuais não se somam. O controle mede
somente tamanho, registrado como `column_json_bytes`.

Em cada fonte dividimos o tempo mediano do perfil pelo do JSON. A mediana dessas seis razões foi
151,77× na escrita e 10,69× na leitura do TCF. Em quick ficou em 2,04× e 7,93×.
Uma razão maior que 1 indica mais tempo. Em Adult a leitura de quick custa mais que a do TCF padrão.
Em Online Retail a escrita padrão é o maior custo observado. A busca merece investigação
antes de usar esse caminho numa requisição com orçamento curto.

## Método

O Shaper extrai linhas inteiras de hubs locais, estratifica por uma coluna e conserva
as combinações observadas entre os campos. Os dados incluem cinco fontes observacionais
e TPC-H gerado. O IBGE está ordenado por UF, o que favorece repetições consecutivas.
Os JSONs de resultados registram origem, tabela, semente, ordem, estrato, campo associado,
número de pares distintos e dimensões. Há um sorteio por tamanho e fonte. As cinco
repetições medem variação de execução sobre os mesmos dados. Não estimam incerteza amostral.

Cada escrita parte de uma lista de registros, inclusive a transposição. JSON usa
`ensure_ascii=False`, separadores compactos e números finitos. Cada leitura reconstrói
todos os registros. O programa confere em disco a igualdade do JSON compacto reconstruído,
inclusive ordem e tipos, antes de medir. As tarefas são intercaladas em ordem pseudoaleatória.
Tempo de consulta ao banco, importação, transferência, UTF-8 do transporte e disco ficam fora
do cronômetro. O ensaio não mede memória nem latência até a primeira linha.

Quick é restrito a registros retangulares com a mesma ordem de chaves e sem quebras de linha.
Grava colunas literais. Com nulos, usa o corpo com escapes e RLE. Para colunas sem nulos,
só tenta RLE se houver ao menos oito linhas e as quatro primeiras coincidirem.
Mantém a representação menor entre as duas candidatas nesse caso. O leitor é `tcf.decode`.
Essa heurística pode ignorar repetições mais adiante. O pacote não exporta esse perfil.

## Reprodução

Com os [hubs locais](../../../datasets/canonical/) e o pacote instalado, rode da raiz em um diretório de saída novo.
O comando usa o processador instalado. Para conferir a distribuição universal, instale a wheel num ambiente limpo.

```sh
python -m scripts.bench_perf.profiles --out .venv/comparacao --sizes 100 1000 --repeats 5
```

O programa grava entradas, arquivos intermediários e reconstruções em subpastas da saída.
Os dados individuais ficam locais. Publique somente `outputs/results.json`.
Para verificar a lógica sem bancos, use os [testes com entradas pequenas](../../../tests/test_profiles.py).
