-- P0 (Fase 2, issue #60): anonimização de uma cópia do banco de produção.
--
-- Executado por docker/scripts/restaurar_anonimizado.sh.
-- Executar SOMENTE sobre a cópia restaurada localmente, nunca em produção.
-- Idempotente. Preserva toda a estrutura (FKs, status, datas, territórios,
-- indicadores) e remove o que identifica pessoas físicas.
--
-- Mantido de propósito:
--   ieb_atividaderegistro.local  -> necessário para o backfill de TI (B1)
--   nomes de organizações, projetos, atividades, planos, TIs, UCs
--   cargos (não identificam a pessoa sem o nome)
--
-- Sem BEGIN/COMMIT aqui: o script roda com `psql --single-transaction`, e o
-- teste executa dentro da transação do TestCase.
-- Coberto por src/ieb/tests/test_scripts_p0_anonimizacao.py.

-- Usuários: identificador sintético, e-mail sintético, senha inutilizável.
UPDATE auth_user SET
    username   = 'usuario' || id,
    email      = 'usuario' || id || '@anon.local',
    first_name = '',
    last_name  = '',
    password   = '!' || md5(random()::text || id::text);

-- allauth guarda e-mails em tabela própria, com (user, email) único e e-mail
-- verificado único. O primário acompanha auth_user.email; os demais recebem
-- valor próprio pelo id da linha, para não colidirem.
UPDATE account_emailaddress SET
    email = CASE WHEN "primary" THEN 'usuario' || user_id || '@anon.local'
                 ELSE 'usuario' || user_id || '-' || id || '@anon.local' END;

-- Pessoas físicas da equipe (CPF em texto claro).
UPDATE ieb_equipe SET
    nome = 'Pessoa ' || id,
    cpf  = '';

-- Registro de atividade: textos livres podem conter nomes e contatos.
UPDATE ieb_atividaderegistro SET
    descricao         = CASE WHEN descricao         <> '' THEN '[texto removido]' ELSE '' END,
    comentarios       = CASE WHEN comentarios       <> '' THEN '[texto removido]' ELSE '' END,
    desafios          = CASE WHEN desafios          <> '' THEN '[texto removido]' ELSE '' END,
    propostas         = CASE WHEN propostas         <> '' THEN '[texto removido]' ELSE '' END,
    sucesso           = CASE WHEN sucesso           <> '' THEN '[texto removido]' ELSE '' END,
    melhores_praticas = CASE WHEN melhores_praticas <> '' THEN '[texto removido]' ELSE '' END,
    subatividade_outro = CASE WHEN subatividade_outro <> '' THEN '[texto removido]' ELSE '' END,
    email_organizacao = '';

-- Dados pessoais sensíveis (LGPD art. 5º, II): tudo.
UPDATE ieb_indigena SET
    nome      = 'Indígena ' || id,
    etnia     = '',
    genero    = '',
    cpf       = '',
    rg        = '',
    data_nasc = DATE '1900-01-01';

UPDATE ieb_formacaoindigena SET
    formacao = CASE WHEN formacao <> '' THEN '[texto removido]' ELSE '' END;

-- Representantes e coordenadores (pessoas) em cadastros de organizações.
UPDATE ieb_oisregional SET nome_repr = '', cnpj = '', endereco = '';
UPDATE ieb_oislocal    SET nome_repr = '', cnpj = '', endereco = '';
UPDATE ieb_cr          SET coordenador = '';
UPDATE ieb_ctl         SET coordenador = '';
UPDATE ieb_dsei        SET coordenador = '';
UPDATE ieb_escola      SET coordenador = '';
UPDATE ieb_professores SET nome = 'Professor ' || id;
UPDATE ieb_ais           SET nome = 'AIS ' || id;

-- Anexos: o arquivo não vai no dump, mas o caminho guarda o nome original
-- enviado (ex.: lista_<nome da pessoa>.pdf). Troca por nome sintético.
UPDATE ieb_atividaderegistrofoto SET
    foto           = 'fotos/anon_' || id || '.jpg',
    foto_thumbnail = CASE WHEN foto_thumbnail <> '' THEN 'fotos/thumbnails/anon_' || id || '.jpg' ELSE '' END;
UPDATE ieb_atividaderegistrolistapresenca SET
    arquivo = 'listas_presenca/anon_' || id || '.pdf';

-- Estado volátil que carrega identidade ou representação de objetos.
TRUNCATE django_session;
TRUNCATE django_admin_log;
TRUNCATE django_celery_results_taskresult;

-- Verificação: deve retornar zero linhas.
SELECT tabela, restantes
FROM (
    SELECT 'auth_user' AS tabela, count(*) AS restantes FROM auth_user
     WHERE email NOT LIKE '%@anon.local' OR first_name <> '' OR last_name <> ''
    UNION ALL
    SELECT 'account_emailaddress', count(*) FROM account_emailaddress
     WHERE email NOT LIKE '%@anon.local'
    UNION ALL
    SELECT 'ieb_equipe', count(*) FROM ieb_equipe WHERE cpf <> ''
    UNION ALL
    SELECT 'ieb_indigena', count(*) FROM ieb_indigena
     WHERE cpf <> '' OR rg <> '' OR etnia <> ''
    UNION ALL
    SELECT 'ieb_ais', count(*) FROM ieb_ais
     WHERE nome NOT LIKE 'AIS %'
    UNION ALL
    SELECT 'ieb_professores', count(*) FROM ieb_professores
     WHERE nome NOT LIKE 'Professor %'
    UNION ALL
    SELECT 'ieb_atividaderegistro', count(*) FROM ieb_atividaderegistro
     WHERE email_organizacao IS NOT NULL AND email_organizacao <> ''
    UNION ALL
    SELECT 'ieb_atividaderegistrofoto', count(*) FROM ieb_atividaderegistrofoto
     WHERE foto NOT LIKE 'fotos/anon\_%' OR (foto_thumbnail <> '' AND foto_thumbnail NOT LIKE 'fotos/thumbnails/anon\_%')
    UNION ALL
    SELECT 'ieb_atividaderegistrolistapresenca', count(*) FROM ieb_atividaderegistrolistapresenca
     WHERE arquivo NOT LIKE 'listas_presenca/anon\_%'
) AS verificacoes
WHERE restantes > 0;
