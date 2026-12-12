from datetime import datetime
from zoneinfo import ZoneInfo

from sala_livre.services.disponibilidade_service import Intervalo, calcular_intervalos_livres

FUSO = ZoneInfo("America/Sao_Paulo")
ABERTURA = datetime(2027, 3, 11, 7, 0, tzinfo=FUSO)
FECHAMENTO = datetime(2027, 3, 11, 20, 0, tzinfo=FUSO)


def h(hora: int, minuto: int = 0) -> datetime:
    return datetime(2027, 3, 11, hora, minuto, tzinfo=FUSO)


def intervalo(inicio: datetime, fim: datetime) -> Intervalo:
    return Intervalo(inicio, fim)


def test_sem_reservas_o_dia_inteiro_esta_livre() -> None:
    assert calcular_intervalos_livres(ABERTURA, FECHAMENTO, []) == [intervalo(ABERTURA, FECHAMENTO)]


def test_reserva_no_meio_divide_o_dia_em_dois() -> None:
    ocupados = [intervalo(h(10), h(11))]

    assert calcular_intervalos_livres(ABERTURA, FECHAMENTO, ocupados) == [
        intervalo(h(7), h(10)),
        intervalo(h(11), h(20)),
    ]


def test_reserva_na_abertura_deixa_livre_so_depois_dela() -> None:
    ocupados = [intervalo(h(7), h(9))]

    assert calcular_intervalos_livres(ABERTURA, FECHAMENTO, ocupados) == [intervalo(h(9), h(20))]


def test_reserva_ate_o_fechamento_deixa_livre_so_antes_dela() -> None:
    ocupados = [intervalo(h(18), h(20))]

    assert calcular_intervalos_livres(ABERTURA, FECHAMENTO, ocupados) == [intervalo(h(7), h(18))]


def test_reservas_encostadas_nao_geram_intervalo_vazio_entre_elas() -> None:
    ocupados = [intervalo(h(10), h(11)), intervalo(h(11), h(12))]

    assert calcular_intervalos_livres(ABERTURA, FECHAMENTO, ocupados) == [
        intervalo(h(7), h(10)),
        intervalo(h(12), h(20)),
    ]


def test_reservas_fora_de_ordem_sao_tratadas_corretamente() -> None:
    ocupados = [intervalo(h(15), h(16)), intervalo(h(9), h(10))]

    assert calcular_intervalos_livres(ABERTURA, FECHAMENTO, ocupados) == [
        intervalo(h(7), h(9)),
        intervalo(h(10), h(15)),
        intervalo(h(16), h(20)),
    ]


def test_intervalos_ocupados_sobrepostos_sao_unidos() -> None:
    ocupados = [intervalo(h(9), h(11)), intervalo(h(10), h(12))]

    assert calcular_intervalos_livres(ABERTURA, FECHAMENTO, ocupados) == [
        intervalo(h(7), h(9)),
        intervalo(h(12), h(20)),
    ]


def test_ocupado_que_comeca_antes_do_inicio_da_consulta() -> None:
    inicio_consulta = h(10)
    ocupados = [intervalo(h(9, 30), h(10, 30))]

    assert calcular_intervalos_livres(inicio_consulta, FECHAMENTO, ocupados) == [
        intervalo(h(10, 30), h(20))
    ]


def test_dia_totalmente_ocupado_nao_tem_intervalos_livres() -> None:
    ocupados = [
        intervalo(h(7), h(11)),
        intervalo(h(11), h(15)),
        intervalo(h(15), h(19)),
        intervalo(h(19), h(20)),
    ]

    assert calcular_intervalos_livres(ABERTURA, FECHAMENTO, ocupados) == []


def test_ocupado_contido_dentro_de_outro() -> None:
    ocupados = [intervalo(h(9), h(12)), intervalo(h(10), h(11)), intervalo(h(13), h(14))]

    assert calcular_intervalos_livres(ABERTURA, FECHAMENTO, ocupados) == [
        intervalo(h(7), h(9)),
        intervalo(h(12), h(13)),
        intervalo(h(14), h(20)),
    ]
