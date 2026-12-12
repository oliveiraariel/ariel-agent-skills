# Sistema completo • full-system/v1

Use para uma iniciativa nova com escopo de entrega integral, após o responsável escolher esse processo. Para correções pequenas, preserve a governança existente. Nunca ative por conta própria em um projeto com regras concorrentes.

## Primeira conversa

1. Descubra as fontes existentes. Se só há uma ideia, pergunte quem enfrenta o problema, como executa a tarefa hoje e o que demonstraria sucesso. Não presuma tecnologias nem crie código.
2. Apresente um rascunho de visão, o que está fora da primeira versão e dúvidas que mudam o escopo. Faça uma rodada curta de perguntas com exemplos. Registre decisão, origem, autor, data, alternativas, versão e IDs afetados. Separe proposta de aprovação.
3. Com autorização de escrita, inicialize no repositório do produto usando a CLI do Adaptive compatível. Passe o caminho absoluto do JSON desta referência. Se a CLI estiver ausente, use o roteiro manual e informe que o controle automático não está ativo.

```sh
adaptive-engineering init --profile /caminho/documentation-governance/references/full-system-v1.json
adaptive-engineering status
adaptive-engineering interview
```

Siga o [roteiro de entrevista](phase-interview.md) em cada fase. O aceite exige respostas ou dispensas justificadas para todas as perguntas registradas, inclusive as adicionais.

A sequência do [perfil](full-system-v1.json) identifica as perguntas, entregas, skills e critérios de cada fase. A cópia local fixa a versão. Produza a ata da fase em docs/engineering/ID.md. Inclua fontes, escopo, decisões, dúvidas, artefatos e evidências. No plano, classifique os 20 DOC do [catálogo](artifact-catalog.md) com responsável e localização. Justifique cada dispensa condicional. Exija cobertura do DOC-07 no perfil completo. Um artefato pode ser seção ou referência.

## Dados e entrega

- Antes de escolher a tecnologia, modele o domínio e valide exemplos. Em 06 registre entidades, atributos, vínculos e cardinalidades. Em 07 revise chaves, integridade e normalização. Em 08 planeje tipos, índices, migração e recuperação. Se não houver persistência, registre a justificativa para revisão humana. Antecipe decisões de arquitetura necessárias ao desenho físico.
- Na fase 03, grave docs/engineering/trace.json como lista JSON de critérios ativos. Inclua RNFs mensuráveis. A partir da fase 10, cada tarefa de escrita deve incluir em inputs ao menos um identificador de critério aplicável. Mantenha regras históricas fora do conjunto ativo.
- Em 10 e 11 trabalhe por fluxos completos. Teste desde o início. Em 12, use docs/engineering/results.json com uma linha por critério, evidência rastreável e versão comum. A aprovação humana verifica a veracidade dos resultados e a correspondência com o código.
- Em 13 confira pacote, hash, versão, instalação e reversão. Publicação exige autorização separada. Em 14 registre monitoramento, recuperação ensaiada, responsável, suporte, mudança e desativação.

Exemplos de linhas para trace.json e results.json, respectivamente, sem valor de evidência real:

```json
[{"rule":"RN-01","requirement":"RF-01","scenario":"UC-01","criterion":"CA-01","expected":"Duplicidade recusada sem criar outro registro"}]
```

```json
[{"criterion":"CA-01","component":"src/accounts.py","test":"test_duplicate","version":"v1.0.0-rc1","result":"PASS","evidence":"docs/engineering/tests/duplicate.txt"}]
```

## Continuidade

Antes de retomar, confira status, decisões vigentes e evidências. Os agentes redigem e propõem. O responsável revisa e registra o aceite fora do worker. Se uma fonte aprovada mudar, interrompa as tarefas afetadas, preserve o histórico Git e reabra a primeira fase impactada. Uma execução parcial não autoriza avanço. A entrega deve distinguir intenção, implementação, verificação e aceite.
