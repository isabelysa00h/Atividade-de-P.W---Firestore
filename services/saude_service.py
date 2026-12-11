"""Fórmulas de IMC, peso ideal, percentual de gordura (Deurenberg) e progresso de metas.

Observação: as faixas de classificação de gordura seguem a tabela do ACE
(American Council on Exercise), a mais usada em apps de fitness. Elas estão
centralizadas em FAIXAS_GORDURA para facilitar ajustes.
"""

# Classificação OMS do IMC: (limite superior exclusivo, rótulo)
FAIXAS_IMC = [
    (18.5, "Magreza"),
    (25.0, "Normal"),
    (30.0, "Sobrepeso"),
]
ROTULO_OBESIDADE = "Obesidade"

# Percentual de gordura: (limite superior inclusivo, rótulo), por sexo (1 = homem, 0 = mulher)
FAIXAS_GORDURA = {
    1: [(5.0, "Essencial"), (13.0, "Atlético"), (17.0, "Fitness"), (24.0, "Aceitável")],
    0: [(13.0, "Essencial"), (20.0, "Atlético"), (24.0, "Fitness"), (31.0, "Aceitável")],
}


def calcular_imc(peso_kg, altura_m):
    return round(peso_kg / (altura_m ** 2), 2)


def classificar_imc(imc):
    for limite, rotulo in FAIXAS_IMC:
        if imc < limite:
            return rotulo
    return ROTULO_OBESIDADE


def peso_ideal(altura_m):
    """Peso ideal pelo IMC central (22 kg/m²) e faixa saudável (18,5 a 24,9)."""
    return {
        "central": round(22.0 * altura_m ** 2, 1),
        "minimo": round(18.5 * altura_m ** 2, 1),
        "maximo": round(24.9 * altura_m ** 2, 1),
    }


def calcular_percentual_gordura(imc, idade, sexo):
    """Fórmula de Deurenberg: %Gordura = 1,20×IMC + 0,23×Idade − 10,8×Sexo − 5,4."""
    return round(1.20 * imc + 0.23 * idade - 10.8 * sexo - 5.4, 1)


def classificar_gordura(percentual, sexo):
    for limite, rotulo in FAIXAS_GORDURA[int(sexo)]:
        if percentual <= limite:
            return rotulo
    return ROTULO_OBESIDADE


def calcular_metricas(peso_kg, altura_m, idade, sexo):
    """Pacote completo de métricas usado no cadastro de medições e na calculadora pública."""
    imc = calcular_imc(peso_kg, altura_m)
    gordura = calcular_percentual_gordura(imc, idade, sexo)
    return {
        "peso": round(peso_kg, 2),
        "altura": round(altura_m, 2),
        "imc": imc,
        "classificacao_imc": classificar_imc(imc),
        "percentual_gordura": gordura,
        "classificacao_gordura": classificar_gordura(gordura, sexo),
        "peso_ideal": peso_ideal(altura_m),
    }


def calcular_progresso_meta(meta, historico):
    """Percentual (0 a 100) de progresso de uma meta.

    Usa o primeiro registro como ponto de partida e o último como valor atual.
    Metas de 'gordura' acompanham o % de gordura; metas de 'peso' acompanham o peso.
    """
    if not historico:
        return 0.0
    campo = "percentual_gordura" if meta.get("tipo") == "gordura" else "peso"
    inicio = historico[0].get(campo)
    atual = historico[-1].get(campo)
    alvo = float(meta.get("valor_alvo", 0))
    if inicio is None or atual is None or inicio == alvo:
        return 100.0 if atual is not None and atual == alvo else 0.0
    progresso = (inicio - atual) / (inicio - alvo) * 100
    return round(max(0.0, min(100.0, progresso)), 1)
