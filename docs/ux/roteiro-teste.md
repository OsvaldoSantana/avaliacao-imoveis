# Roteiro do teste de usabilidade do protótipo (S2-06)

Protótipo: as 6 telas (Caso e documentos, Vistoria, Amostras, Cálculo, Laudo, Revisão e entrega), com o caso
sintético `sintetico-01` e os dois estados de erro de S2-05. Sessão individual de 40 minutos, remota ou
presencial, com um moderador e, se possível, um observador que anota.

## Participantes

- Mínimo de 3 e meta de 5 (tarefa D-08 do dono).
- Perfil: engenheiro civil ou arquiteto que já fez laudo de avaliação pela NBR 14653 (ao menos 2); profissional que
  coleta amostras ou faz vistoria (ao menos 1); se possível, quem revisa laudos (perito ou assistente técnico).
- Fora: pessoas que participaram do projeto. Nenhum participante usa caso real: só o sintético.
- Identificação só por código (P1, P2…). Nome e contato ficam fora do repositório.

## Termo de consentimento (ler e pedir um "sim" antes de começar)

> Este é um teste do sistema, não de você: se algo der errado, o problema é do protótipo. A participação é
> voluntária e anônima: suas respostas aparecem só com um código (P1, P2…). Você pode parar a qualquer momento,
> sem explicar por quê. Com a sua autorização, gravamos apenas a tela, para rever os passos; sem autorização,
> só anotamos. A gravação, se houver, é apagada ao fim da análise, em até 30 dias. Podemos começar? E a gravação
> de tela, você autoriza?

## Como conduzir

1. Pedir que pense em voz alta. Não ajudar durante a tarefa; se o participante travar por 1 minuto, perguntar
   "o que você esperava encontrar?" e anotar como ajuda.
2. Cronometrar do fim da leitura do enunciado até o participante dizer "terminei" ou o tempo-limite.
3. Sucesso = critério observável atingido sem ajuda. Com ajuda = sucesso parcial. Anotar no CSV
   (`sucesso`: S, P ou N).
4. Depois das 5 tarefas, aplicar o SUS e fazer as duas perguntas abertas do fim.

## Tarefa 1 — Abrir o caso e conferir os documentos

- Enunciado: "Você recebeu este caso de ITCD. Confira se os documentos necessários estão anexados e diga qual
  está faltando, se algum."
- Critério de sucesso: o participante chega à tela Caso e documentos e aponta corretamente a pendência mostrada
  pelo protótipo (ou diz que não há).
- Tempo-limite: 3 minutos.
- Termina em: Caso e documentos.

## Tarefa 2 — Registrar a vistoria e seguir para as amostras

- Enunciado: "A vistoria foi feita. Registre que o imóvel está em estado regular de conservação e siga para a
  pesquisa de mercado."
- Critério de sucesso: o participante preenche o estado de conservação na Vistoria e avança para Amostras pelo
  botão de próximo passo, sem voltar ao início.
- Tempo-limite: 3 minutos.
- Termina em: Amostras.

## Tarefa 3 — Resolver uma amostra inválida (estado de erro)

- Enunciado: "Uma das amostras foi recusada pelo sistema. Descubra por quê e o que você faria com ela."
- Critério de sucesso: o participante encontra o aviso no estado `amostra-invalida` (duplicada ou unitário fora
  da faixa), diz em voz alta o motivo mostrado e indica a ação: corrigir o dado ou confirmar a amostra
  (`confirmada = S`), sabendo que sem confirmação ela não entra no cálculo.
- Tempo-limite: 4 minutos.
- Termina em: Amostras.

## Tarefa 4 — Entender o resultado do cálculo

- Enunciado: "Qual é o valor adotado, por qual método, e por que uma das amostras de terreno ficou de fora? O
  resultado atende ao grau que a Sefaz costuma pedir?"
- Critério de sucesso: o participante lê o valor adotado (R$ 1.466.000,00), o método (comparativo), explica que
  T6 foi excluída por Chauvenet e lê os graus de fundamentação e de precisão. Ao ver o estado
  `metodo-insuficiente`, diz o que falta (mais amostras).
- Tempo-limite: 5 minutos.
- Termina em: Cálculo.

## Tarefa 5 — Revisar e entregar o laudo

- Enunciado: "Revise o laudo e deixe-o pronto para entrega à Sefaz-GO."
- Critério de sucesso: o participante passa por Laudo e por Revisão e entrega, encontra a memória de cálculo e o
  confronto com o valor da Sefaz e marca o laudo como pronto.
- Tempo-limite: 5 minutos.
- Termina em: Revisão e entrega.

## Qual fluxo de passos fica

O protótipo junta "Caso" e "Documentos" num passo só e acrescenta "Revisão e entrega"; o `docs/planejamento.md`
tem 6 passos diferentes (Caso, Documentos, Vistoria, Amostras, Cálculo, Laudo). Durante as tarefas 1, 2 e 5,
observar e anotar:

- se o participante procura os documentos fora da tela do caso (sinal de que eles merecem passo próprio);
- se volta do Laudo para conferir algo antes de entregar (sinal de que "Revisão e entrega" é útil);
- quantas vezes usa a navegação lateral em vez do botão de próximo passo;
- comentários espontâneos sobre a ordem dos passos.

Decisão: fica o fluxo do protótipo se, em pelo menos 3 participantes, as tarefas 1 e 5 forem concluídas sem
ajuda e ninguém procurar documentos fora do passo do caso; caso contrário, volta-se aos passos do planejamento e
o ponto vira item do sprint seguinte.

## Questionário SUS (System Usability Scale)

Escala de 1 (discordo totalmente) a 5 (concordo totalmente), na ordem padrão:

1. Eu acho que gostaria de usar este sistema com frequência.
2. Eu achei o sistema desnecessariamente complexo.
3. Eu achei o sistema fácil de usar.
4. Eu acho que precisaria do apoio de alguém com conhecimento técnico para conseguir usar o sistema.
5. Eu achei que as várias funções do sistema estão bem integradas.
6. Eu achei que há incoerência demais no sistema.
7. Eu imagino que a maioria das pessoas aprenderia a usar este sistema rapidamente.
8. Eu achei o sistema muito complicado de usar.
9. Eu me senti confiante usando o sistema.
10. Eu precisei aprender muitas coisas antes de conseguir usar o sistema.

Pontuação: itens ímpares valem (resposta − 1); itens pares valem (5 − resposta); a soma dos 10 vezes 2,5 dá a
nota de 0 a 100. Meta do projeto (`docs/planejamento.md`): SUS ≥ 80 na média dos participantes. Entre 68 (a
média usual da escala) e 80, o protótipo passa com os problemas de gravidade alta corrigidos antes do código;
abaixo de 68, o fluxo volta para redesenho e novo teste.

Perguntas abertas, ao fim: "O que você mudaria primeiro?" e "Em que momento você ficou em dúvida sobre o que
fazer?"

## Registro

Respostas em `docs/ux/sus-respostas-modelo.csv` (modelo): uma linha por participante e tarefa (T1 a T5), com
`sucesso` e `tempo_s` e `q1` a `q10` vazios, e uma linha a mais por participante com `tarefa = SUS`, só com
`q1` a `q10`. Assim cada participante entra uma vez na média do SUS. Participantes só por código. A síntese (nota SUS
média, taxa de sucesso por tarefa, problemas por gravidade) vai para `docs/ux/resultado-teste.md`.
