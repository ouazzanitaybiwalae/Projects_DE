-- ============================================================
-- Tables résumées pour le tableau de bord Power BI
-- (à partir de ton entrepôt : company_dim, skills_dim,
--  job_postings_fact, skills_job_dim)
-- ============================================================

-- 1) offres_agg : 1 ligne = mois x rôle x pays x mode de travail
--    -> tendance, rôles, pays, télétravail, fiabilité du salaire
SELECT
    CAST(DATE_TRUNC('month', job_posted_date) AS DATE)       AS mois,
    job_title_short                                           AS role,
    COALESCE(job_country, 'Inconnu')                          AS pays,
    CASE WHEN job_work_from_home THEN 'Télétravail'
         WHEN NOT job_work_from_home THEN 'Sur site'
         ELSE 'Inconnu' END                                   AS mode_travail,
    COUNT(*)                                                  AS nb_offres,
    COUNT(salary_year_avg)                                    AS nb_avec_salaire,
    COALESCE(SUM(salary_year_avg), 0)                         AS somme_salaire
FROM job_postings_fact
WHERE job_posted_date IS NOT NULL
GROUP BY ALL;

-- 2) skills_agg : 1 ligne = rôle x compétence
--    -> top compétences, cloud/DevOps, salaire vs demande
SELECT
    f.job_title_short                                         AS role,
    s.skills                                                  AS competence,
    s.type                                                    AS categorie,
    COUNT(*)                                                  AS nb_offres,
    COUNT(f.salary_year_avg)                                  AS nb_avec_salaire,
    COALESCE(SUM(f.salary_year_avg), 0)                       AS somme_salaire
FROM skills_job_dim sj
JOIN job_postings_fact f ON f.job_id   = sj.job_id
JOIN skills_dim        s ON s.skill_id = sj.skill_id
GROUP BY ALL;

-- 3) companies_agg : top 50 entreprises par rôle
--    (sans limite, il y aurait des centaines de milliers de lignes)
WITH c AS (
    SELECT
        f.job_title_short AS role,
        d.name            AS entreprise,
        COUNT(*)          AS nb_offres
    FROM job_postings_fact f
    JOIN company_dim d ON d.company_id = f.company_id
    GROUP BY ALL
)
SELECT *
FROM c
QUALIFY ROW_NUMBER() OVER (PARTITION BY role ORDER BY nb_offres DESC, entreprise) <= 50;

-- 4) dim_role : liste des rôles (sert de segment commun aux 3 tables)
SELECT DISTINCT job_title_short AS role
FROM job_postings_fact
WHERE job_title_short IS NOT NULL
ORDER BY 1;