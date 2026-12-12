# Continuidade de engenharia

Use o Adaptive com suporte a progress_version 1. Na raiz exclusiva de cada produto, após autorização, inicialize o perfil full-system/v1 e execute `adaptive-project register` para acompanhamento local. Quando o manifesto já existir, consulte `adaptive-engineering status`, `adaptive-engineering interview` e `adaptive-project show`. Não reinicialize. Se o formato antigo não tiver atividades, proponha a migração documentada no Adaptive.

O plano começa com 100 pontos. Cada fase traz atividades e sua distribuição interna. Discuta a estimativa, exceções e impacto no escopo com o responsável. Identifique fase, atividade e critério em inputs de cada Work Unit. Exemplo para backend com critério existente na matriz.

```json
["10-1", "CA-01"]
```

1. Consulte a pergunta disponível e as dependências. Ao mudar uma resposta, revise as atividades afetadas e seus vínculos. Não confunda resposta com aceite.
2. Na ata da fase, relacione atividade, perguntas, DOCs, requisito, regra, cenário, critério, código e teste aplicáveis. Registre limitações, evidência e retomada. Não exponha segredos ou dados pessoais. O manifesto inclui respostas e pode ser versionado.
3. Workers só propõem resultados. Ao encerrar a execução, indique ao operador quais atividades estão em revisão. Só o operador registra o aceite com evidência verificável ou dispensa justificada. A aprovação de fase aceita em conjunto as atividades previstas ainda sem avaliação individual. Exige revisão explícita da ata, de todas as atividades e dos critérios. Bloqueios e reaberturas precisam de resolução.
4. Para retomada, confronte o último checkpoint e o manifesto com a evidência. Não aprove por silêncio, heartbeat, tempo gasto, commit ou sucesso do worker. Uma nova revisão do manifesto exige nova execução. Havendo divergência, preserve o histórico e solicite revisão.
5. Ao encerrar o dia, resuma decisões, pendências, evidências e próximo passo. Quando autorizado, solicite `adaptive-project checkpoint`. Diferencie salvamento local, backup e confirmação remota. Somente o proprietário habilita sincronização, escolhe repositório privado, caminhos e credenciais. Nunca envie arquivos diretamente para main.
