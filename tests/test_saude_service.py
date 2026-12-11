import pytest

from services import saude_service as s


def test_imc_formula_and_classes():
    assert s.calcular_imc(70.5, 1.75) == 23.02
    assert s.classificar_imc(17.0) == "Magreza"
    assert s.classificar_imc(18.5) == "Normal"
    assert s.classificar_imc(24.99) == "Normal"
    assert s.classificar_imc(25.0) == "Sobrepeso"
    assert s.classificar_imc(30.0) == "Obesidade"


def test_peso_ideal():
    ideal = s.peso_ideal(1.75)
    assert ideal["central"] == 67.4
    assert ideal["minimo"] == 56.7
    assert ideal["maximo"] == 76.3


def test_deurenberg_formula_homem_e_mulher():
    # 1,20×IMC + 0,23×idade − 10,8×sexo − 5,4
    assert s.calcular_percentual_gordura(23.0, 30, 1) == round(1.2 * 23 + 0.23 * 30 - 10.8 - 5.4, 1)
    assert s.calcular_percentual_gordura(23.0, 30, 0) == round(1.2 * 23 + 0.23 * 30 - 5.4, 1)


@pytest.mark.parametrize(
    "percentual, sexo, esperado",
    [(4.0, 1, "Essencial"), (10.0, 1, "Atlético"), (15.0, 1, "Fitness"), (20.0, 1, "Aceitável"), (30.0, 1, "Obesidade"),
     (12.0, 0, "Essencial"), (18.0, 0, "Atlético"), (22.0, 0, "Fitness"), (28.0, 0, "Aceitável"), (33.0, 0, "Obesidade")],
)
def test_classificacao_gordura_por_sexo(percentual, sexo, esperado):
    assert s.classificar_gordura(percentual, sexo) == esperado


def test_calcular_metricas_pacote_completo():
    m = s.calcular_metricas(70.5, 1.75, 25, 1)
    assert set(m) >= {"peso", "imc", "classificacao_imc", "percentual_gordura", "classificacao_gordura", "peso_ideal"}
    assert m["imc"] == 23.02
    assert m["classificacao_imc"] == "Normal"


def test_progresso_meta_gordura_entre_inicio_e_alvo():
    historico = [{"percentual_gordura": 22.0}, {"percentual_gordura": 18.0}]
    meta = {"tipo": "gordura", "valor_alvo": 18.0}
    assert s.calcular_progresso_meta(meta, historico) == 100.0
    historico = [{"percentual_gordura": 22.0}, {"percentual_gordura": 20.0}]
    assert s.calcular_progresso_meta(meta, historico) == 50.0


def test_progresso_meta_limitado_entre_0_e_100_e_sem_historico():
    meta = {"tipo": "peso", "valor_alvo": 69.0}
    assert s.calcular_progresso_meta(meta, []) == 0.0
    assert s.calcular_progresso_meta(meta, [{"peso": 70.0}, {"peso": 80.0}]) == 0.0
    assert s.calcular_progresso_meta(meta, [{"peso": 70.0}, {"peso": 60.0}]) == 100.0
