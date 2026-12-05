import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from pathlib import Path

from app.seed_data import CASES, FONTE_SEED, MINUTAS, ORIENTACOES


DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "eleven_brain.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS casos (
    id TEXT PRIMARY KEY, area TEXT NOT NULL, tipo_demanda TEXT NOT NULL,
    resumo_fatos TEXT NOT NULL, questao_juridica TEXT NOT NULL, encaminhamento TEXT,
    situacao TEXT NOT NULL, resultado TEXT, fonte TEXT NOT NULL,
    data_registro TEXT NOT NULL, responsavel TEXT, sintetico INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS fatos (
    id INTEGER PRIMARY KEY AUTOINCREMENT, caso_id TEXT NOT NULL REFERENCES casos(id) ON DELETE CASCADE,
    chave TEXT NOT NULL, descricao TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS documentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT, caso_id TEXT NOT NULL REFERENCES casos(id) ON DELETE CASCADE,
    chave TEXT NOT NULL, nome TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('apresentado','pendente'))
);
CREATE TABLE IF NOT EXISTS orientacoes (
    id TEXT PRIMARY KEY, titulo TEXT NOT NULL, area TEXT NOT NULL, tipo_demanda TEXT,
    texto TEXT NOT NULL, documentos_exigidos TEXT NOT NULL, informacoes_confirmar TEXT NOT NULL,
    proximos_passos TEXT NOT NULL, checklist_peticao TEXT NOT NULL, versao TEXT NOT NULL,
    vigente_desde TEXT NOT NULL, fonte TEXT NOT NULL, fatos_gatilho TEXT NOT NULL DEFAULT '[]',
    vigente INTEGER NOT NULL DEFAULT 1, substituida_por TEXT
);
CREATE TABLE IF NOT EXISTS minutas (
    id TEXT PRIMARY KEY, caso_id TEXT REFERENCES casos(id) ON DELETE SET NULL,
    texto TEXT NOT NULL, criado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS relacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT, origem_tipo TEXT NOT NULL, origem_id TEXT NOT NULL,
    relacao TEXT NOT NULL, destino_tipo TEXT NOT NULL, destino_id TEXT NOT NULL, criado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS usuarios (
    id TEXT PRIMARY KEY, nome TEXT NOT NULL, senha_hash TEXT, ativo INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS sessoes (
    token TEXT PRIMARY KEY,
    usuario_id TEXT NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    criado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS caso_responsaveis (
    caso_id TEXT NOT NULL REFERENCES casos(id) ON DELETE CASCADE,
    usuario_id TEXT NOT NULL REFERENCES usuarios(id),
    PRIMARY KEY(caso_id, usuario_id)
);
CREATE INDEX IF NOT EXISTS idx_casos_categoria ON casos(area, tipo_demanda);
CREATE INDEX IF NOT EXISTS idx_fatos_caso ON fatos(caso_id);
CREATE INDEX IF NOT EXISTS idx_documentos_caso ON documentos(caso_id);
CREATE INDEX IF NOT EXISTS idx_relacoes_origem ON relacoes(origem_tipo, origem_id);
CREATE INDEX IF NOT EXISTS idx_sessoes_usuario ON sessoes(usuario_id);
CREATE INDEX IF NOT EXISTS idx_caso_responsaveis_usuario ON caso_responsaveis(usuario_id, caso_id);
"""


def db_path():
    return Path(os.environ.get("DB_PATH", str(DEFAULT_DB_PATH)))


def connect():
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def connect_readonly():
    uri = f"{db_path().resolve().as_uri()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA query_only = ON")
    return conn


def _json(value):
    return json.dumps(value, ensure_ascii=False)


def _password_hash(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310_000)
    return f"{salt.hex()}${digest.hex()}"


def senha_valida(password, stored):
    if not stored:
        return False
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310_000)
    return hmac.compare_digest(actual, expected)


def _seed_users(conn):
    if conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]:
        return False
    users = [
        ("ESTAGIARIO1", "Estagiário 1", _password_hash("DJXI")),
        ("ESTAGIARIO2", "Estagiária 2", None),
        ("ESTAGIARIO3", "Estagiário 3", None),
        ("ESTAGIARIO4", "Estagiária 4", None),
    ]
    conn.executemany(
        "INSERT INTO usuarios(id,nome,senha_hash,ativo) VALUES (?,?,?,1)", users,
    )
    return True


def _seed_case_responsaveis(conn):
    if conn.execute("SELECT COUNT(*) FROM caso_responsaveis").fetchone()[0]:
        return False
    assignment = {
        "DJ-SINT-0001": ["ESTAGIARIO1"],
        "DJ-SINT-0002": ["ESTAGIARIO2"],
        "DJ-SINT-0003": ["ESTAGIARIO3"],
        "DJ-SINT-0004": ["ESTAGIARIO4"],
        "DJ-SINT-0005": ["ESTAGIARIO1", "ESTAGIARIO2"],
        "DJ-SINT-0006": ["ESTAGIARIO2"],
        "DJ-SINT-0007": ["ESTAGIARIO3"],
        "DJ-SINT-0008": ["ESTAGIARIO1"],
        "DJ-SINT-0009": ["ESTAGIARIO4"],
        "DJ-SINT-0010": ["ESTAGIARIO2", "ESTAGIARIO3"],
        "DJ-SINT-0011": ["ESTAGIARIO1"],
        "DJ-SINT-0012": ["ESTAGIARIO4"],
        "DJ-SINT-0013": ["ESTAGIARIO3"],
        "DJ-SINT-0014": ["ESTAGIARIO2"],
        "DJ-SINT-0015": ["ESTAGIARIO1", "ESTAGIARIO4"],
        "DJ-SINT-0016": ["ESTAGIARIO4"],
        "DJ-SINT-0017": ["ESTAGIARIO3"],
        "DJ-SINT-0018": ["ESTAGIARIO2"],
        "DJ-SINT-0019": ["ESTAGIARIO1"],
        "DJ-SINT-0020": ["ESTAGIARIO4"],
        "DJ-SINT-0021": ["ESTAGIARIO2"],
        "DJ-SINT-0022": ["ESTAGIARIO3"],
    }
    for case_id, user_ids in assignment.items():
        if conn.execute("SELECT 1 FROM casos WHERE id=?", (case_id,)).fetchone():
            conn.executemany(
                "INSERT INTO caso_responsaveis(caso_id,usuario_id) VALUES (?,?)",
                [(case_id, user_id) for user_id in user_ids],
            )
    return True


def _insert_case(conn, case):
    conn.execute(
        """INSERT OR REPLACE INTO casos
        (id,area,tipo_demanda,resumo_fatos,questao_juridica,encaminhamento,situacao,
         resultado,fonte,data_registro,responsavel,sintetico)
         VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        tuple(case[key] for key in (
            "id", "area", "tipo_demanda", "resumo_fatos", "questao_juridica",
            "encaminhamento", "situacao", "resultado", "fonte", "data_registro",
            "responsavel", "sintetico",
        )),
    )
    conn.execute("DELETE FROM fatos WHERE caso_id=?", (case["id"],))
    conn.execute("DELETE FROM documentos WHERE caso_id=?", (case["id"],))
    for fact in case.get("fatos", []):
        from app.vocabulario import fato_por_chave
        entry = fato_por_chave(fact, case["area"])
        conn.execute(
            "INSERT INTO fatos(caso_id,chave,descricao) VALUES (?,?,?)",
            (case["id"], fact, entry["descricao"] if entry else fact.replace("_", " ")),
        )
    from app.vocabulario import documento_por_chave
    for key, status in case.get("documentos", {}).items():
        entry = documento_por_chave(key, case["area"])
        conn.execute(
            "INSERT INTO documentos(caso_id,chave,nome,status) VALUES (?,?,?,?)",
            (case["id"], key, entry["nome"] if entry else key.replace("_", " "), status),
        )


def _add_case_relations(conn, case_id):
    from datetime import datetime, timezone

    stamp = datetime.now(timezone.utc).isoformat()
    conn.execute("DELETE FROM relacoes WHERE origem_tipo='caso' AND origem_id=?", (case_id,))
    conn.execute("DELETE FROM relacoes WHERE destino_tipo='caso' AND destino_id=?", (case_id,))
    for row in conn.execute("SELECT id,chave FROM fatos WHERE caso_id=?", (case_id,)):
        conn.execute(
            "INSERT INTO relacoes(origem_tipo,origem_id,relacao,destino_tipo,destino_id,criado_em) VALUES (?,?,?,?,?,?)",
            ("fato", str(row["id"]), "fato pertence ao caso", "caso", case_id, stamp),
        )
    for row in conn.execute("SELECT id,chave FROM documentos WHERE caso_id=?", (case_id,)):
        conn.execute(
            "INSERT INTO relacoes(origem_tipo,origem_id,relacao,destino_tipo,destino_id,criado_em) VALUES (?,?,?,?,?,?)",
            ("documento", str(row["id"]), "documento pertence ao caso", "caso", case_id, stamp),
        )
    row = conn.execute("SELECT situacao,resultado,encaminhamento FROM casos WHERE id=?", (case_id,)).fetchone()
    if row["resultado"] is not None:
        conn.execute(
            "INSERT INTO relacoes(origem_tipo,origem_id,relacao,destino_tipo,destino_id,criado_em) VALUES (?,?,?,?,?,?)",
            ("caso", case_id, "resultado foi classificado como", "resultado", row["resultado"], stamp),
        )
    if row["encaminhamento"]:
        conn.execute(
            "INSERT INTO relacoes(origem_tipo,origem_id,relacao,destino_tipo,destino_id,criado_em) VALUES (?,?,?,?,?,?)",
            ("caso", case_id, "encaminhado para", "encaminhamento", row["encaminhamento"], stamp),
        )
    facts = conn.execute("SELECT chave FROM fatos WHERE caso_id=?", (case_id,)).fetchall()
    for fact in facts:
        other_rows = conn.execute(
            """SELECT DISTINCT f.caso_id FROM fatos f JOIN casos c ON c.id=f.caso_id
               WHERE f.chave=? AND f.caso_id<>? ORDER BY f.caso_id""",
            (fact["chave"], case_id),
        ).fetchall()
        for other in other_rows:
            conn.execute(
                """INSERT INTO relacoes(origem_tipo,origem_id,relacao,destino_tipo,destino_id,criado_em)
                   VALUES ('caso',?,'fato é semelhante a outro caso','caso',?,?)""",
                (case_id, other["caso_id"], stamp),
            )
    rebuild_case_responsible_relations(conn, case_id)


def _seed(conn):
    for case in CASES:
        _insert_case(conn, case)
    for orientation in ORIENTACOES:
        conn.execute(
            """INSERT OR REPLACE INTO orientacoes
            (id,titulo,area,tipo_demanda,texto,documentos_exigidos,informacoes_confirmar,
             proximos_passos,checklist_peticao,versao,vigente_desde,fonte,fatos_gatilho,
             vigente,substituida_por) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                orientation["id"], orientation["titulo"], orientation["area"],
                orientation["tipo_demanda"], orientation["texto"],
                _json(orientation["documentos_exigidos"]),
                _json(orientation["informacoes_confirmar"]), _json(orientation["proximos_passos"]),
                _json(orientation["checklist_peticao"]), orientation["versao"],
                orientation["vigente_desde"], orientation["fonte"],
                _json(orientation["fatos_gatilho"]), orientation["vigente"],
                orientation["substituida_por"],
            ),
        )
    for minute in MINUTAS:
        conn.execute(
            "INSERT OR REPLACE INTO minutas(id,caso_id,texto,criado_em) VALUES (?,?,?,?)",
            (minute["id"], minute["caso_id"], minute["texto"], minute["criado_em"]),
        )
    for case in CASES:
        _add_case_relations(conn, case["id"])
    from datetime import datetime, timezone
    stamp = datetime.now(timezone.utc).isoformat()
    for orientation in ORIENTACOES:
        if orientation["vigente"]:
            category = f"{orientation['area']}/{orientation['tipo_demanda']}" if orientation["tipo_demanda"] else orientation["area"]
            conn.execute(
                """INSERT INTO relacoes(origem_tipo,origem_id,relacao,destino_tipo,destino_id,criado_em)
                   VALUES ('orientacao',?,'orientação se aplica à categoria','categoria',?,?)""",
                (orientation["id"], category, stamp),
            )
    for minute in MINUTAS:
        conn.execute(
            """INSERT INTO relacoes(origem_tipo,origem_id,relacao,destino_tipo,destino_id,criado_em)
               VALUES ('minuta',?,'minuta pertence ao caso','caso',?,?)""",
            (minute["id"], minute["caso_id"], stamp),
        )


def init_db():
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        relations_changed = False
        if conn.execute("SELECT COUNT(*) FROM casos").fetchone()[0] == 0:
            _seed(conn)
        _seed_users(conn)
        if _seed_case_responsaveis(conn):
            relations_changed = True
        if relations_changed:
            rebuild_case_relations(conn)
        conn.commit()
    finally:
        conn.close()


def get_connection():
    init_db()
    return connect()


def rebuild_case_relations(conn):
    ids = [r["id"] for r in conn.execute("SELECT id FROM casos")]
    conn.execute("DELETE FROM relacoes WHERE origem_tipo='caso' OR destino_tipo='caso'")
    for case_id in ids:
        _add_case_relations(conn, case_id)
    from datetime import datetime, timezone
    stamp = datetime.now(timezone.utc).isoformat()
    for minute in conn.execute("SELECT id,caso_id FROM minutas WHERE caso_id IS NOT NULL"):
        conn.execute(
            """INSERT INTO relacoes(origem_tipo,origem_id,relacao,destino_tipo,destino_id,criado_em)
               VALUES ('minuta',?,'minuta pertence ao caso','caso',?,?)""",
            (minute["id"], minute["caso_id"], stamp),
        )


def case_responsaveis(conn, case_id):
    return [dict(row) for row in conn.execute(
        """SELECT u.id,u.nome FROM caso_responsaveis cr
           JOIN usuarios u ON u.id=cr.usuario_id
           WHERE cr.caso_id=? ORDER BY u.id""",
        (case_id,),
    ).fetchall()]


def replace_case_responsaveis(conn, case_id, user_ids):
    conn.execute("DELETE FROM caso_responsaveis WHERE caso_id=?", (case_id,))
    conn.executemany(
        "INSERT INTO caso_responsaveis(caso_id,usuario_id) VALUES (?,?)",
        [(case_id, user_id) for user_id in user_ids],
    )


def rebuild_case_responsible_relations(conn, case_id):
    from datetime import datetime, timezone

    conn.execute(
        "DELETE FROM relacoes WHERE origem_tipo='caso' AND origem_id=? AND relacao='tem_responsavel'",
        (case_id,),
    )
    stamp = datetime.now(timezone.utc).isoformat()
    for responsible in conn.execute(
        "SELECT usuario_id FROM caso_responsaveis WHERE caso_id=? ORDER BY usuario_id",
        (case_id,),
    ):
        conn.execute(
            """INSERT INTO relacoes(origem_tipo,origem_id,relacao,destino_tipo,destino_id,criado_em)
               VALUES ('caso',?,'tem_responsavel','usuario',?,?)""",
            (case_id, responsible["usuario_id"], stamp),
        )


def serialize_orientation(row, complete=True):
    item = dict(row)
    for key in ("documentos_exigidos", "informacoes_confirmar", "proximos_passos", "checklist_peticao", "fatos_gatilho"):
        item[key] = json.loads(item[key] or "[]")
    return item
