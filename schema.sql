CREATE TABLE IF NOT EXISTS fichas_inativas (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome TEXT NOT NULL,
    cpf TEXT NOT NULL DEFAULT '',
    endereco TEXT NOT NULL DEFAULT '',
    cidade TEXT NOT NULL DEFAULT '',
    pasta TEXT NOT NULL,
    numero INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS fichas_inativas_pasta_numero_idx
    ON fichas_inativas (pasta, numero);
