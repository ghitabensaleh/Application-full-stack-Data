-- Joué une seule fois, au premier démarrage du volume : crée la base dédiée aux tests pytest,
-- pour que la suite ne touche jamais aux données de développement.
CREATE DATABASE gearshare_test;
