"""Testes unitários das regras R2 a R7: funções puras, sem banco, focados nos limites exatos."""

from datetime import UTC, datetime, timedelta

import pytest

from sala_livre.core.exceptions import ConflitoError, RegraNegocioError
from sala_livre.models.reserva import Reserva, StatusReserva
from sala_livre.models.sala import Sala
from sala_livre.services import regras_reserva as regras
from tests.apoio import AGORA, em


class TestR2InicioNoFuturo:
    def test_inicio_um_minuto_depois_de_agora_e_aceito(self) -> None:
        regras.validar_inicio_no_futuro(AGORA + timedelta(minutes=1), AGORA)

    @pytest.mark.parametrize("inicio", [AGORA, AGORA - timedelta(minutes=1)])
    def test_inicio_agora_ou_no_passado_e_rejeitado(self, inicio: datetime) -> None:
        with pytest.raises(RegraNegocioError):
            regras.validar_inicio_no_futuro(inicio, AGORA)


class TestR3Duracao:
    @pytest.mark.parametrize("minutos", [30, 90, 240])
    def test_duracao_entre_30_minutos_e_4_horas_e_aceita(self, minutos: int) -> None:
        regras.validar_duracao(em(11, 10), em(11, 10) + timedelta(minutes=minutos))

    @pytest.mark.parametrize("minutos", [29, 241])
    def test_duracao_fora_dos_limites_e_rejeitada(self, minutos: int) -> None:
        with pytest.raises(RegraNegocioError):
            regras.validar_duracao(em(11, 10), em(11, 10) + timedelta(minutes=minutos))


class TestR4HorarioDeFuncionamento:
    @pytest.mark.parametrize(
        ("inicio", "fim"),
        [(em(11, 7), em(11, 8)), (em(11, 19), em(11, 20))],
        ids=["comeca_as_07h", "termina_as_20h"],
    )
    def test_reserva_dentro_da_janela_e_aceita(self, inicio: datetime, fim: datetime) -> None:
        regras.validar_horario_de_funcionamento(inicio, fim)

    @pytest.mark.parametrize(
        ("inicio", "fim"),
        [
            (em(11, 6, 59), em(11, 8)),
            (em(11, 19), em(11, 20, 1)),
            (em(11, 22), em(12, 1)),
        ],
        ids=["comeca_antes_das_07h", "termina_depois_das_20h", "atravessa_a_meia_noite"],
    )
    def test_reserva_fora_da_janela_e_rejeitada(self, inicio: datetime, fim: datetime) -> None:
        with pytest.raises(RegraNegocioError):
            regras.validar_horario_de_funcionamento(inicio, fim)

    def test_horario_enviado_em_utc_e_convertido_para_o_fuso_da_empresa(self) -> None:
        # 10:00 UTC = 07:00 em Brasília (aceito); 09:30 UTC = 06:30 (rejeitado)
        regras.validar_horario_de_funcionamento(
            datetime(2027, 3, 11, 10, 0, tzinfo=UTC), datetime(2027, 3, 11, 11, 0, tzinfo=UTC)
        )
        with pytest.raises(RegraNegocioError):
            regras.validar_horario_de_funcionamento(
                datetime(2027, 3, 11, 9, 30, tzinfo=UTC), datetime(2027, 3, 11, 11, 0, tzinfo=UTC)
            )


class TestR5LimiteDeReservasFuturas:
    def test_ate_duas_reservas_futuras_permite_mais_uma(self) -> None:
        regras.validar_limite_de_reservas_futuras(2)

    def test_tres_reservas_futuras_bloqueia_novas(self) -> None:
        with pytest.raises(ConflitoError):
            regras.validar_limite_de_reservas_futuras(3)


class TestR6Cancelamento:
    @staticmethod
    def _reserva(inicio: datetime, status: StatusReserva = StatusReserva.ATIVA) -> Reserva:
        return Reserva(inicio=inicio, fim=inicio + timedelta(hours=1), status=status)

    def test_cancelamento_com_exatamente_1_hora_de_antecedencia_e_aceito(self) -> None:
        regras.validar_cancelamento(self._reserva(AGORA + timedelta(hours=1)), AGORA)

    def test_cancelamento_com_menos_de_1_hora_de_antecedencia_e_rejeitado(self) -> None:
        with pytest.raises(ConflitoError):
            regras.validar_cancelamento(self._reserva(AGORA + timedelta(minutes=59)), AGORA)

    def test_reserva_ja_cancelada_nao_pode_ser_cancelada_de_novo(self) -> None:
        reserva = self._reserva(AGORA + timedelta(days=1), StatusReserva.CANCELADA)

        with pytest.raises(ConflitoError):
            regras.validar_cancelamento(reserva, AGORA)


class TestR7SalaAtiva:
    def test_sala_ativa_e_aceita(self) -> None:
        regras.validar_sala_ativa(Sala(ativa=True))

    def test_sala_inativa_e_rejeitada(self) -> None:
        with pytest.raises(ConflitoError):
            regras.validar_sala_ativa(Sala(ativa=False))
