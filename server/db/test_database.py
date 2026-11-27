# Idempotence de db_init() sur la vraie base cypherhome (MongoDB démarré, server/.env rempli).
# Non destructif : db_init() ne crée que ce qui manque.
from db.database import db_connect, db_init

COLLECTIONS = ("measures", "events", "images", "users")


def test_db_init_idempotent():
    db = db_connect()
    db_init(db)
    indexes = {name: db[name].index_information() for name in COLLECTIONS}
    config = db.config.find_one()
    db_init(db)
    assert {name: db[name].index_information() for name in COLLECTIONS} == indexes
    assert db.config.count_documents({}) == 1
    assert db.config.find_one() == config
