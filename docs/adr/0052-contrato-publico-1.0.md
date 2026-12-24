# ADR-0052 — Estabilizar a API e a leitura de `#TCF.8` na série 1.x

**Estado** aceito para a versão 1.0.0. A decisão sobre assinatura e
compatibilidade de leitura é substituída pelo [ADR-0053](0053-assinatura-publica.md).
As regras de API, omissão e limites continuam vigentes. O versionamento do pacote passa a ser
semântico, conforme [ADR-0024](0024-pre-1.0-versioning-git-as-compat.md).
O acoplamento do minor ao formato no [ADR-0028](0028-pre-1.0-versioning-minor-format-coupling-release-cadence.md)
se aplica aos pacotes 0.x.

## Decisão e alcance

A 1.0 estabiliza as exportações públicas, as assinaturas e o comportamento
documentado em [API](../reference/api.md). A série 1.x preserva a leitura dos
documentos válidos da 1.0. Incompatibilidades intencionais exigem versão maior.
O número do pacote não é gravado no arquivo. Manter a assinatura atual evita
recodificar arquivos válidos de 0.8.5 e mantém os dois conjuntos de referência.

A geração interna do encoder, funções privadas, ferramentas auxiliares e tempos
de execução podem evoluir. O contrato preserva os dados suportados e a ordem
com as opções padrão. Não promete o mesmo plano de busca para toda entrada.
Resultados de referência exigem verificação de conteúdo, tamanho e reconstrução
em [sintéticos](../../tests/test_regression_v1_baseline.py) e
[amostras](../../tests/test_real_world_snapshots.py).

## O que o leitor pode deduzir

| Regra | Responsabilidade |
|---|---|
| Obrigatório em documento independente | Assinatura, forma, declarações de tipo necessárias, limites entre corpos e identificador de transformação efetivamente aplicada. |
| Deduzido | Contagem pelos corpos e marcadores, tamanho final pelo restante disponível e reconstrução de registros pelo discriminador R. |
| Convencional | Tamanho hexadecimal, string sem tag de tipo, nome final abreviado quando permitido. O nome vazio tem representação própria. |
| Acordo externo | `stamp=False` permite o corpo avulso da coluna textual. `drop_names=True` seleciona chaves posicionais. O chamador conserva a versão, o mapa de nomes e as definições de nature personalizadas que precisar reutilizar. |

Uma coluna textual sem carimbo pode ser indistinguível de texto comum. O leitor
de corpo avulso assume a gramática atual. Para persistência, use o carimbo padrão.
Se a aplicação exige documento autônomo, confira a assinatura antes de decodificar.
O leitor rejeita versões declaradas desconhecidas e não tenta recuperar nomes
omitidos. A opção `sort_by` autoriza outra ordem e não armazena uma permutação
inversa. A [especificação](../algorithms/TCF-format.pt-BR.md) detalha os modos.

## Recursos e dados externos

O limite de elementos é por coluna e nível de array. Um registro muito largo,
uma string longa ou a composição de fragmentos pode consumir muita memória mesmo
com poucas linhas. A projeção verifica as colunas que lê. A contagem estrutural
isolada pode avisar sobre divergência sem materializar a tabela. Os
[testes de limites](../../tests/test_decode_max_length.py) distinguem esses casos.

A API pressupõe insumos confiáveis. Para cargas externas, restrinja entrada,
tempo e memória em processo isolado. Um orçamento global configurável fica
como melhoria aditiva. O formato não autentica o conteúdo.

## Alternativas

Renumerar a assinatura sem alterar a gramática exigiria migração sem benefício
de representação. Generalizar a supressão de cabeçalhos aumentaria a dependência
de informação externa. O perfil de escrita rápida fica no laboratório até que
valide as duas pontas sob as mesmas garantias e em dados independentes.
