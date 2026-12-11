"""Implementação mínima em memória da API do Firestore usada pelo projeto (para testes)."""


class FakeSnapshot:
    def __init__(self, doc_id, data):
        self.id = doc_id
        self._data = data
        self.exists = data is not None

    def to_dict(self):
        return dict(self._data) if self._data is not None else None


class FakeDocRef:
    def __init__(self, store, collection, doc_id):
        self._store = store
        self._collection = collection
        self.id = doc_id

    def _bucket(self):
        return self._store.setdefault(self._collection, {})

    def get(self):
        data = self._bucket().get(self.id)
        return FakeSnapshot(self.id, data)

    def set(self, data):
        self._bucket()[self.id] = dict(data)

    def update(self, data):
        if self.id not in self._bucket():
            raise ValueError("NOT_FOUND")
        self._bucket()[self.id].update(data)

    def delete(self):
        self._bucket().pop(self.id, None)


class FakeQuery:
    def __init__(self, store, collection, filters=()):
        self._store = store
        self._collection = collection
        self._filters = tuple(filters)

    def where(self, field, op, value):
        assert op == "==", "fake só suporta igualdade"
        return FakeQuery(self._store, self._collection, self._filters + ((field, value),))

    def stream(self):
        for doc_id, data in list(self._store.get(self._collection, {}).items()):
            if all(data.get(f) == v for f, v in self._filters):
                yield FakeSnapshot(doc_id, data)


class FakeCollection(FakeQuery):
    def document(self, doc_id):
        return FakeDocRef(self._store, self._collection, doc_id)


class FakeFirestore:
    def __init__(self):
        self._store = {}

    def collection(self, name):
        return FakeCollection(self._store, name)

    def raw(self, name):
        return self._store.get(name, {})
