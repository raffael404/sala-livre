class ErroAplicacao(Exception):
    status_code: int = 400

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem


class NaoAutenticadoError(ErroAplicacao):
    status_code = 401


class ProibidoError(ErroAplicacao):
    status_code = 403


class NaoEncontradoError(ErroAplicacao):
    status_code = 404


class ConflitoError(ErroAplicacao):
    status_code = 409


class RegraNegocioError(ErroAplicacao):
    status_code = 422
