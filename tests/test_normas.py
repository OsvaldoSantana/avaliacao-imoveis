from avaliacao import normas


def test_normas_carregam_e_tem_versao() -> None:
    assert normas.nbr().versao == "NBR 14653-2:2011"
    assert normas.nbr().precisao.nivel_confianca == 0.80
    assert normas.nbr().campo_arbitrio.amplitude == 0.15


def test_heidecke_tem_oito_estados_crescentes() -> None:
    estados = normas.tabelas().heidecke.estados
    valores = [estados[e].percentual for e in "abcdefgh"]
    assert valores == sorted(valores)
    assert valores[0] == 0.0


def test_chauvenet_crescente_de_3_a_30() -> None:
    c = normas.tabelas().chauvenet.criticos
    assert sorted(c) == list(range(3, 31))
    assert [c[n] for n in sorted(c)] == sorted(c.values())


def test_hash_das_normas_e_estavel() -> None:
    assert normas.hash_normas() == normas.hash_normas()
    assert len(normas.hash_normas()) == 64
