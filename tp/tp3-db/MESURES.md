# Mesures `EXPLAIN ANALYZE` (TP3, étape 5)

Volume : 200 000 items générés en une instruction, puis `ANALYZE items;`.

```sql
INSERT INTO items (owner_id, titre, tarif_jour)
SELECT 1, 'Item de test ' || n, round((1 + random() * 50)::numeric, 2)
FROM generate_series(1, 200000) AS n;
ANALYZE items;
```

PostgreSQL 16 dans Docker (Mac, puce ARM). Les temps varient d'une exécution à l'autre : ce qui
compte, c'est le type de nœud et l'ordre de grandeur.

## Recherche par titre exact

`SELECT * FROM items WHERE titre = 'Item de test 123456';`

| | Nœud | Temps d'exécution |
|---|---|---|
| Sans index | `Seq Scan on items` | 22,4 ms |
| Avec `CREATE INDEX idx_items_titre ON items (titre)` | `Index Scan using idx_items_titre` | 0,19 ms |

**Facteur d'accélération : environ ×118.** Sans index, PostgreSQL lit les 200 004 lignes pour en
garder une. Avec l'index, il descend directement dans l'arbre B-tree jusqu'à la bonne valeur.

## (a) Joker en tête : `LIKE '%123456'`

`Seq Scan`, 21,0 ms, même avec l'index sur `titre`.

Un B-tree est trié sur le **début** de la chaîne. Une recherche qui ne connaît que la fin ne
peut pas s'en servir : il faut tout lire. (Un index trigramme `pg_trgm` répondrait à ce besoin.)

## (b) Index sur un booléen : `disponible`

Après `CREATE INDEX idx_items_disponible ON items (disponible)` et `ANALYZE` :

| Filtre | Lignes concernées | Nœud | Temps |
|---|---|---|---|
| `disponible = TRUE` | 200 004 (toutes) | `Seq Scan` | 24,1 ms |
| `disponible = FALSE` | 0 | `Index Scan using idx_items_disponible` | 0,08 ms |

Pour `TRUE`, toutes les lignes correspondent : passer par l'index puis lire chaque ligne coûterait
plus cher que tout lire d'un bloc, donc le planificateur l'ignore. Pour `FALSE`, presque aucune
ligne ne correspond, et l'index devient très efficace. Un index n'est utile que si la condition
est **sélective**.

## Bonus : joker en fin, `LIKE 'Item de test 12345%'`

Avec l'index `idx_items_titre` (B-tree simple) : `Seq Scan`, 18,8 ms.

Contre-intuitif : même avec le joker en fin, l'index **ne sert pas**. La base utilise la collation
`en_US.utf8`, dont l'ordre de tri n'est pas l'ordre octet par octet sur lequel repose une recherche
par préfixe. Pour qu'un `LIKE 'debut%'` utilise un index, il faudrait un index avec la classe
d'opérateurs `text_pattern_ops`, ou une base en collation `C`.
