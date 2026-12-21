-- P1 (Fase 2, issue #60): medição do estado dos dados antes das migrations.
--
-- Somente leitura. Executar sobre a cópia anonimizada (ver docker/scripts/README.md).
-- Cada consulta começa com um marcador "@@ nome" em linha de comentário;
-- docker/scripts/p1_estado_dados.sh e test_scripts_p0_anonimizacao.py rodam uma a uma.
--
-- Alimenta: A3 (órfãos), A5 (metas sobrepostas), B1 (casamento de TI),
-- B2 (incoerências), A1 (finalizados sem Pessoas), DEC-6 (códigos duplicados).

-- @@ volumes
SELECT 'projeto' AS tabela, count(*) FROM ieb_projeto
UNION ALL SELECT 'componente', count(*) FROM ieb_componente
UNION ALL SELECT 'atividade', count(*) FROM ieb_atividade
UNION ALL SELECT 'indicador', count(*) FROM ieb_indicador
UNION ALL SELECT 'indicador_financiador', count(*) FROM ieb_indicadorfinanciador
UNION ALL SELECT 'meta', count(*) FROM ieb_meta
UNION ALL SELECT 'meta_financiador', count(*) FROM ieb_metafinanciador
UNION ALL SELECT 'registro_total', count(*) FROM ieb_atividaderegistro
UNION ALL SELECT 'registro_finalizado_ativo', count(*) FROM ieb_atividaderegistro
          WHERE status = 'finalizado' AND deleted_at IS NULL
UNION ALL SELECT 'registro_rascunho_ativo', count(*) FROM ieb_atividaderegistro
          WHERE status = 'rascunho' AND deleted_at IS NULL
UNION ALL SELECT 'registro_deletado', count(*) FROM ieb_atividaderegistro WHERE deleted_at IS NOT NULL
UNION ALL SELECT 'tis', count(*) FROM ieb_tis
UNION ALL SELECT 'tis_com_geom', count(*) FROM ieb_tis WHERE geom IS NOT NULL
UNION ALL SELECT 'uc', count(*) FROM ieb_uc
UNION ALL SELECT 'pa', count(*) FROM ieb_pa
UNION ALL SELECT 'tuc', count(*) FROM ieb_tuc
UNION ALL SELECT 'plano', count(*) FROM ieb_plano
UNION ALL SELECT 'plano_historico', count(*) FROM ieb_planohistorico
UNION ALL SELECT 'indigena', count(*) FROM ieb_indigena
UNION ALL SELECT 'aldeia', count(*) FROM ieb_aldeia
UNION ALL SELECT 'usuarios', count(*) FROM auth_user
UNION ALL SELECT 'membro_equipe', count(*) FROM ieb_membroequipe;

-- @@ orfaos_por_satelite
-- Linhas com indicador E indicador_financiador nulos, nos 15 satélites.
-- Bloqueia a CheckConstraint "pelo menos um" (A3) até serem tratadas.
WITH s AS (
    SELECT 'pessoas' AS satelite, count(*) AS orfaos FROM ieb_pessoas WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'organizacoes', count(*) FROM ieb_organizacoes WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'area', count(*) FROM ieb_area WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'areasprotegidas', count(*) FROM ieb_areasprotegidas WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'evento', count(*) FROM ieb_evento WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'rede', count(*) FROM ieb_rede WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'pequenoprojeto', count(*) FROM ieb_pequenoprojeto WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'fundo', count(*) FROM ieb_fundo WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'planos', count(*) FROM ieb_planos WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'parcerias', count(*) FROM ieb_parcerias WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'produtos', count(*) FROM ieb_produtos WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'contratos', count(*) FROM ieb_contratos WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'leis', count(*) FROM ieb_leis WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'mobilizados', count(*) FROM ieb_mobilizados WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
    UNION ALL SELECT 'atividaderegistromodelo', count(*) FROM ieb_atividaderegistromodelo WHERE indicador_id IS NULL AND indicador_financiador_id IS NULL
)
SELECT * FROM s ORDER BY orfaos DESC, satelite;

-- @@ orfaos_pessoas_classificados
-- Pessoas órfãs: "virtual" quando a atividade não tem nenhum indicador IEB
-- do tipo pessoas (candidato a IEB-PART); "ambiguo" quando tem (precisa
-- de inferência pela Meta ou decisão manual). Inclui status do registro.
SELECT
    CASE WHEN EXISTS (
        SELECT 1 FROM ieb_meta m JOIN ieb_indicador i ON i.id = m.indicador_id
        WHERE m.atividade_id = ar.atividade_id AND i.tipo = 'pessoas'
    ) THEN 'ambiguo' ELSE 'virtual' END AS classe,
    ar.status,
    (ar.deleted_at IS NOT NULL) AS deletado,
    count(*) AS linhas,
    sum(p.total_pessoas) AS total_pessoas
FROM ieb_pessoas p
JOIN ieb_atividaderegistro ar ON ar.id = p.atividade_registro_id
WHERE p.indicador_id IS NULL AND p.indicador_financiador_id IS NULL
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;

-- @@ indicador_codigo_duplicado
-- DEC-6 exige UniqueConstraint(codigo) em ieb_indicador.
SELECT codigo, count(*) AS n, string_agg(id::text, ',') AS ids
FROM ieb_indicador
GROUP BY codigo
HAVING count(*) > 1
ORDER BY n DESC;

-- @@ metas_sobrepostas
-- Pares de metas da mesma atividade+indicador com período sobreposto.
-- data_inicio nula = desde sempre (DEC-2). Bloqueia a ExclusionConstraint (A5).
SELECT a.id AS meta_a, b.id AS meta_b, a.atividade_id, a.indicador_id,
       a.data_inicio AS ini_a, a.data AS fim_a,
       b.data_inicio AS ini_b, b.data AS fim_b
FROM ieb_meta a
JOIN ieb_meta b
  ON b.atividade_id = a.atividade_id
 AND b.indicador_id = a.indicador_id
 AND b.id > a.id
 AND daterange(coalesce(a.data_inicio, '-infinity'::date), a.data, '[]')
     && daterange(coalesce(b.data_inicio, '-infinity'::date), b.data, '[]')
ORDER BY a.atividade_id, a.indicador_id, a.id;

-- @@ metas_fin_sobrepostas
SELECT a.id AS meta_a, b.id AS meta_b, a.atividade_id, a.indicador_financiador_id,
       a.data_inicio AS ini_a, a.data AS fim_a,
       b.data_inicio AS ini_b, b.data AS fim_b
FROM ieb_metafinanciador a
JOIN ieb_metafinanciador b
  ON b.atividade_id = a.atividade_id
 AND b.indicador_financiador_id = a.indicador_financiador_id
 AND b.id > a.id
 AND daterange(coalesce(a.data_inicio, '-infinity'::date), a.data, '[]')
     && daterange(coalesce(b.data_inicio, '-infinity'::date), b.data, '[]')
ORDER BY a.atividade_id, a.indicador_financiador_id, a.id;

-- @@ registros_local_ti
-- Taxa de casamento do backfill de B1: local no formato "<nome> — TI[ (regiao)]"
-- e nome existente em ieb_tis. 'sem_padrao' = local livre (anterior a D12/D13).
SELECT
    CASE
        WHEN ar.local !~ '^(.+) — TI( \(.+\))?$' THEN 'sem_padrao'
        WHEN t.id IS NOT NULL THEN 'casa_com_ti'
        ELSE 'padrao_sem_ti'
    END AS classe,
    ar.status,
    count(*) AS registros
FROM ieb_atividaderegistro ar
LEFT JOIN ieb_tis t
  ON t.nome = regexp_replace(ar.local, '^(.+) — TI( \(.+\))?$', '\1')
GROUP BY 1, 2
ORDER BY 1, 2;

-- @@ registros_incoerentes
-- B2: componente fora do projeto ou atividade fora do componente.
SELECT ar.id, ar.status, ar.projeto_id, ar.componente_id, c.projeto_id AS projeto_do_componente,
       ar.atividade_id, a.componente_id AS componente_da_atividade
FROM ieb_atividaderegistro ar
LEFT JOIN ieb_componente c ON c.id = ar.componente_id
LEFT JOIN ieb_atividade a ON a.id = ar.atividade_id
WHERE (ar.componente_id IS NOT NULL AND c.projeto_id <> ar.projeto_id)
   OR (ar.atividade_id IS NOT NULL AND a.componente_id IS DISTINCT FROM ar.componente_id)
ORDER BY ar.id;

-- @@ finalizados_sem_pessoas
-- A1 passará a bloquear finalização sem Pessoas válida; quantos já estão assim.
SELECT count(*) AS finalizados_sem_pessoas
FROM ieb_atividaderegistro ar
WHERE ar.status = 'finalizado' AND ar.deleted_at IS NULL
  AND NOT EXISTS (SELECT 1 FROM ieb_pessoas p WHERE p.atividade_registro_id = ar.id);
