# tp5-auth — Authentification et autorisations (TP5)

Le TP5 ajoute les comptes : mots de passe hachés, connexion par jeton JWT, routes protégées,
identité toujours tirée du jeton, et contrôle de propriété (`403`).

Le code fait partie du projet, dans `gearshare/`. Pour voir le dépôt exactement à la fin de la
séance : `git checkout TP5`.

## Ce qui a été fait

| Étape | Résultat | Où |
|---|---|---|
| 0 | `JWT_SECRET` obligatoire, `COOKIE_SECURE` | [`.env.example`](../../gearshare/.env.example), [`core/config.py`](../../gearshare/backend/app/core/config.py) |
| 1 | Hachage PBKDF2 des mots de passe | [`core/security.py`](../../gearshare/backend/app/core/security.py), [`test_security.py`](../../gearshare/backend/tests/test_security.py) |
| 2 à 4 | Inscription, connexion JWT, `get_current_user` | [`routers/auth.py`](../../gearshare/backend/app/routers/auth.py), [`api/deps.py`](../../gearshare/backend/app/api/deps.py) |
| 4 et 5 | Routes protégées, identité du jeton, propriété vérifiée (`403`) | [`services/`](../../gearshare/backend/app/services) |
| 6 | Matrice d'autorisation testée (qui peut faire quoi) | [`test_auth.py`](../../gearshare/backend/tests/test_auth.py), [`test_autorisations.py`](../../gearshare/backend/tests/test_autorisations.py) |
| 7 | Connexion, inscription, déconnexion côté frontend (cookie `HttpOnly`) | [`frontend/app/auth.py`](../../gearshare/frontend/app/auth.py), [`frontend/app/routers/auth.py`](../../gearshare/frontend/app/routers/auth.py) |

Choix de sécurité : même `401` quelle que soit la cause (pas d'indice pour un attaquant), même
message que l'email existe ou non (pas d'énumération des comptes), jamais de `password_hash`
dans une réponse, et le frontend ne connaît pas `JWT_SECRET`.

## Vérifier

```bash
cd gearshare
docker compose exec backend pytest tests/test_auth.py tests/test_autorisations.py tests/test_security.py
```

Puis sur <http://localhost:8000/docs> : `POST /auth/register`, bouton « Authorize », et une route
protégée (`POST /items`) qui répond `401` sans jeton et `201` avec.
