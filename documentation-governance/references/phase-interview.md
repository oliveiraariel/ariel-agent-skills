# Entrevista por fase no OpenClaw

O perfil full-system/v1 inclui perguntas iniciais nas 15 fases. O objetivo é esclarecer decisões relevantes. Três respostas por fase não provam completude.

1. Confirme a raiz do produto. Consulte a visão, o histórico, o catálogo, a matriz de elicitação e as decisões vigentes antes de perguntar. No projeto inicializado, execute `adaptive-engineering --root "$PROJETO" interview`. Se a instalação antiga não oferecer a entrevista, declare a limitação. Não invente respostas ou resultados.
2. Leia a fase, sua pergunta central, as respostas já registradas, o que bloqueia e as perguntas disponíveis. Faça uma pergunta importante ou uma rodada curta de perguntas independentes. Apresente opções, consequência e recomendação. A primeira resposta libera perguntas dependentes. Não repita um fato verificado. Registre sua fonte quando houver autorização.
3. Explore exemplos, exceções, negação de acesso, concorrência, recuperação, critérios mensuráveis e conflitos pelo risco do assunto. Quando uma resposta abrir outro ramo material, registre nova pergunta com ID estável e dependência antes de encerrar. Exemplo de pergunta adicional após Q-V-1:

```sh
adaptive-engineering --root "$PROJETO" ask --id Q-V-4 --after Q-V-1 --doc DOC-01 --text "Quem valida o resultado se houver dois responsáveis?"
```

4. grill-me e grilling permitem entrevista apenas no chat. Para persistência autorizada, grill-with-docs deve usar os comandos do operador. Sem autorização, produza a lista de Q-IDs e informe NOT_PERSISTED. Não exponha segredos no histórico, em argumentos ou no Git. Omitir --text no comando answer lê a resposta pela entrada padrão. Exemplo de decisão autorizada:

```sh
adaptive-engineering --root "$PROJETO" answer --id Q-V-1 --by "Responsável" --state answered --text "Atendentes precisam reduzir o tempo de cadastro de dez para três minutos."
```

5. Uma recomendação fica em proposed. Uma dependência externa fica em blocked com responsável e motivo. Uma dispensa fundamentada usa na. Apenas answered e na liberam dependentes. Uma correção reabre os descendentes. Verifique a revisão a cada rodada. Um conflito com uma fase aprovada exige reabertura pelo responsável.
6. Complete a ata em docs/engineering/ID.md com Q-IDs, decisões, exemplos e pendências. Só peça revisão quando não restarem lacunas materiais e a entrevista indicar ready. Nunca execute approve por iniciativa do agente. Documente dúvidas futuras sem antecipar trabalho de implementação.
7. Para retomar em outra sessão, leia o registro atualizado antes de propor perguntas. Não copie uma segunda lista como fonte concorrente. A cada nova aprovação, reavalie o próximo objetivo com a fase ativa.
