# Les TP, un dossier par séance

Chaque dossier rassemble les livrables d'un TP. Les documents (spec, reviews, mesures) sont
rangés ici ; le code, lui, fait partie du projet dans [`gearshare/`](../gearshare), et le README
de chaque TP indique où le trouver. Chaque TP est aussi marqué par un tag Git qui montre le dépôt
à la fin de la séance (`git checkout TP3`, par exemple ; `git checkout main` pour revenir).

| TP | Dossier | Contenu | Tag |
|---|---|---|---|
| TP1 : API | [`tp1-api/`](tp1-api) | Spec donnée à l'agent, review du code généré | `TP1` |
| TP2 : tests | [`tp2-tests/`](tp2-tests) | Stratégie de tests, couverture, mutations | `TP2` |
| TP3 : PostgreSQL | [`tp3-db/`](tp3-db) | Schéma, requêtes, transactions, index, review du schéma ; se lance seul | `TP3` |
| TP4.1 : frontend | [`tp4.1-frontend/`](tp4.1-frontend) | Frontend séparé, branché sur l'API | `TP4.1` |
| TP4.2 : backend en couches | [`tp4.2-backend-db/`](tp4.2-backend-db) | SQLAlchemy, Alembic, couches ; choix et reviews des migrations | `TP4.2` |
| TP5 : authentification | [`tp5-auth/`](tp5-auth) | Comptes, JWT, routes protégées, propriété | `TP5` |
| TP6 : développement agentique | [`tp6-agentique/`](tp6-agentique) | Instructions, skill, agents, première feature | — |
