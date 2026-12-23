---
title: T-RECOVER-LLM-SCHEMA-MODE, contexto mínimo e suficiência de modelos
status: open
priority: P3
created: 2026-05-27
updated: 2026-12-23
blocked-by: []
related:
  - tickets/T-RECOVER-SCHEMA-MULTI-TABLE.md
  - tickets/T-SHAPER-CODE-HARDENING.md
---

# Contexto e geração de SQL

A fronteira do projeto candidato reúne catálogo semântico, seleção de contexto
e avaliação. O Shaper é um adaptador de amostragem. O compressor fica fora do
caminho da consulta. Ver [método e comandos](../src/llm_query/README.md).

- [x] Gerar o contexto sem registros e sem importar TCF. Usar granularidade,
  tipos e caminhos de chaves declaradas. Permitir estatísticas optativas.
- [x] Separar cobertura de campos, resposta correta, custo e necessidade de
  esclarecimento. Reavaliar respostas gravadas em recortes diferentes.
- [ ] Reservar perguntas e bases inéditas. Comparar os mesmos modelos com
  esquema completo, projeção e estatísticas em condições pareadas.
- [ ] Medir custo por resposta correta, latência de cauda, memória e qualidade
  por intenção antes de recomendar o menor modelo suficiente.
- [ ] Verificar a semântica de filtros e multiplicidade de junções em casos
  com relações compostas, empates, termos desconhecidos e múltiplos caminhos.

Não condicionar o fechamento do formato à avaliação de um provedor de modelos.
