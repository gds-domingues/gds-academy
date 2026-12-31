# Piloto v1 · GDS Academy

Dados sintéticos e separados. Security+ tem A (identidade e acesso) e B (resposta a incidentes), cada um com 40 famílias. Outro livro serve para testar isolamento. Cadastro pelo administrador. Prefixo /api/v1, sem barra final. IDs UUID aleatórios de recurso e tokens opacos por alternativa de cada posição. Sessão Django e CSRF na mesma origem, respostas privadas sem cache. Texto de aula e notas são dados inertes.

- GET /auth/csrf, POST /auth/login {username,password}, GET /me, POST /auth/logout. GET /courses, POST /enrollments {edition}, GET /editions/{id}/chapters. Matrícula única por conta e edição. GET /lessons/{id}, PUT /progress/{lesson} {position,completed}, GET e POST /notes {lesson,text}. Verificar acesso em cada consulta.
- POST /chapters/{id}/attempts inicia ou retoma. GET /attempts/{id} devolve id, estado e items com 20 famílias distintas, ordem e versões congeladas. PUT /attempts/{id}/answers/{slot} recebe selected, revision, confidence e flagged. Revisão antiga dá 409. Sem nota, identificador de família, ordem canônica ou justificativa pública.
- POST /attempts/{id}/submit com Idempotency-Key e confirm_blank. Exigir confirmação para brancos. Fechar sob lock, persistir resultado e XP uma vez. GET /attempts/{id}/result só após entrega. POST /attempts/{id}/retry após reprovação evita as 20 famílias anteriores e minimiza sobreposição se houver menos de 40. GET /me/dashboard, /me/reviews, /me/skills, /me/recommendations.
- Erro {code,message,fields,request_id}. 403 sem autorização ou capítulo bloqueado, 404 recurso alheio, 409 conflito ou resultado prematuro, 422 banco insuficiente, 429 limite. Paginar coleções.

Exemplo público fictício abreviado de uma posição

```json
{"slot":1,"revision":0,"stem":"Como confirmar a identidade da solicitante?","options":[{"id":"tz","text":"Usar canal cadastrado e aplicar o protocolo de verificação"},{"id":"cq","text":"Aceitar o nome informado"},{"id":"pq","text":"Conferir só o setor"},{"id":"ap","text":"Pedir confirmação à gestão"},{"id":"sj","text":"Retornar pelo telefone cadastrado"}],"selected":null,"confidence":null,"flagged":false}
```

Exemplo privado apenas no servidor

```json
{"credits":{"tz":100,"cq":0,"pq":20,"ap":50,"sj":75},"source":"demo/A/1","reason":"O protocolo combina canal independente e verificação de identidade."}
```

Serviço de correção soma inteiros, branco vale zero. Percentual = soma / 20. Só soma > 1600 libera B ou conclui o último capítulo, independente do XP. Revisão explica cada alternativa, sua fonte e a próxima ação.

Verificação com pytest nos nove vetores de ops/vectors.json, bancos 19/20/39/40, troca de usuário e livro, duplo envio e gravação concorrente em PostgreSQL. Vitest para temas, teclado e erros. Playwright para login, retomada após reinício, notas, bloqueio, 1600 → revisão → nova prova → 1605 ou 1620 → B. Verificar duas larguras, axe, zoom, rede e restauração em ambiente separado.
