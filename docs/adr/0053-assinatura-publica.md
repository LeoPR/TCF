# ADR-0053 — Fixar o formato 1.0 em `#TCF1`

**Estado** aceito. Substitui a decisão sobre assinatura e compatibilidade
de leitura do [ADR-0052](0052-contrato-publico-1.0.md).

## Decisão

O arquivo declara as regras para interpretar seus dados. A grafia segue o
[ADR-0001](0001-tcf-format-shebang.md). O primeiro contrato público é
`#TCF1`. O pacote tem seu próprio ciclo. Até um processador 2.0 pode
continuar a produzir arquivos no formato 1.0.

Mudar a busca do OBAT, escolher entre literal e RLE, ajustar o HCC ou usar
outra linguagem é compatível enquanto um leitor do formato 1.0 puder
reconstruir o resultado com a mesma semântica. Uma nova instrução, uma
mudança de interpretação ou uma representação que exija outro leitor
precisa de uma decisão de formato e de uma política de compatibilidade.
O arquivo não identifica qual implementação encontrou a representação.

## Consequências

Os marcadores pré-1.0 serviram ao desenvolvimento. O pacote 1.0.0 saiu com
`#TCF.8`. A correção em 1.0.1 é uma **quebra excepcional de leitura**.
Não há leitor antigo embutido. O pacote 1.0.0 pode interpretar uma assinatura
nova como dado, portanto leitores devem ser atualizados antes dos escritores.
Dados existentes exigem conversão com o pacote de origem, conforme o
[guia de transição](../reference/json-equivalence.md#arquivos-de-controle).

[wire.py](../../src/tcf/wire.py) concentra a assinatura. Os testes de
[regressão](../../tests/test_regression_v1_baseline.py) e do
[leitor](../../tests/test_wire.py) verificam o contrato independentemente
da implementação. A publicação valida também a wheel instalada.
