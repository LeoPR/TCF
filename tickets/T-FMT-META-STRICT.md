---
title: T-FMT-META-STRICT, integridade de metadados e limites de expansão
status: closed
priority: P3
created: 2026-07-10
updated: 2026-12-23
gate: 1.0
blocked-by: []
related:
  - tickets/T-QA-8-material-comprobatorio.md
  - tickets/T-TOOL-TCF-FIX-CORRUPTION.md
  - tickets/T-API-BOUNDARY-CONTRACTS.md
  - experiments/lab/dirty/notas/2026-05/futuras-otimizacoes-formato.md
---

# Integridade dos metadados e limites de expansão

O leitor rejeita estruturas impossíveis de emitir. Uma troca de nome ou de
conteúdo que produza outro documento válido exige integridade externa ao texto
TCF. O registro O-FMT-20 trata do transporte e do armazenamento.

## Garantias verificáveis

- [x] Validar tamanhos, escapes, identificadores de nature, índices do dicionário
  e delimitadores do split. Em `view`, conferir comprimentos entre colunas lidas.
- [x] Rejeitar referências inexistentes, intervalos inválidos e leituras sem
  progresso. Ver [test_decode_corpo_failloud.py](../tests/test_decode_corpo_failloud.py).
- [x] Aplicar [`max_length`](../docs/reference/api.md) em colunas, tabelas,
  registros e hierarquias. Contar repetições simples, sequenciais e periódicas
  juntas antes de expandir o marcador que excede o teto.
  Ver [test_decode_max_length.py](../tests/test_decode_max_length.py).

## Limites e projeções

- [x] Em `view.select()`, comparar o comprimento da projeção com a contagem
  estrutural quando não há índice e limitar a alocação mesmo sem colunas.
  A contagem isolada continua lazy e avisa sobre divergências.
- [x] Verificar largura e composição de fragmentos com limite baixo de
  elementos em [test_decode_max_length.py](../tests/test_decode_max_length.py).
  Os limites da garantia constam no [ADR-0052](../docs/adr/0052-contrato-publico-1.0.md).
- [x] Recusar escapes de prefixo fora da posição inicial, onde o encoder
  emite o caractere literal. Os três prefixos têm contraprova no mesmo teste.
