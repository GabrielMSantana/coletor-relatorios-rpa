-- Estrutura usada pelo robô em produção (SQL Server).
-- Os nomes podem ser trocados pelo .env (TABELA_CREDENCIAIS e TABELA_CONTROLE).

IF SCHEMA_ID('portal') IS NULL EXEC('CREATE SCHEMA portal');
IF SCHEMA_ID('relatorios') IS NULL EXEC('CREATE SCHEMA relatorios');
GO

-- Login do portal por cedente. A senha fica no banco (com acesso restrito),
-- e não no código nem no .env, para poder trocar sem novo deploy.
CREATE TABLE portal.TB_CREDENCIAIS_PORTAL (
    NM_CEDENTE   VARCHAR(100)  NOT NULL PRIMARY KEY,
    DS_URL       VARCHAR(500)  NOT NULL,
    NM_USUARIO   VARCHAR(100)  NOT NULL,
    DS_SENHA     VARCHAR(200)  NOT NULL
);
GO

-- Um registro por arquivo lógico concluído em cada janela.
-- É o que torna o robô idempotente e permite retomar depois de uma falha parcial.
CREATE TABLE relatorios.TB_CONTROLE_ARQUIVOS (
    ID_CONTROLE          INT IDENTITY(1,1) PRIMARY KEY,
    DT_REFERENCIA        DATE          NOT NULL,
    NM_PRODUTO           VARCHAR(30)   NOT NULL,  -- fluxo | acordos | pagamentos
    NM_DESTINO           VARCHAR(30)   NOT NULL,  -- principal | secundario
    NM_PERIODO_EXECUCAO  VARCHAR(10)   NOT NULL,  -- manha | tarde
    NM_CEDENTE           VARCHAR(100)  NOT NULL,
    NM_ARQUIVO_LOGICO    VARCHAR(150)  NOT NULL,  -- ex.: historico_3_meses_parte_2_tarde
    ST_REGISTRO          VARCHAR(20)   NOT NULL,  -- SUCESSO | INDISPONIVEL
    NM_ARQUIVO           VARCHAR(260)  NULL,
    DS_CAMINHO_DESTINO   VARCHAR(500)  NULL,
    DT_INCLUSAO          DATETIME2     NOT NULL DEFAULT SYSDATETIME()
);
GO

-- Atende a consulta de pendências e o IF NOT EXISTS ... WITH (UPDLOCK, HOLDLOCK).
-- Sendo UNIQUE, também é a última barreira contra duplicidade.
CREATE UNIQUE INDEX UX_CONTROLE_ARQUIVO
    ON relatorios.TB_CONTROLE_ARQUIVOS (DT_REFERENCIA, NM_PRODUTO, NM_DESTINO, NM_PERIODO_EXECUCAO, NM_CEDENTE, NM_ARQUIVO_LOGICO)
    INCLUDE (ST_REGISTRO);
GO
