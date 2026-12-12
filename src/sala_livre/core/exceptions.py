class ErroAplicacao(Exception):
    status_code: int = 400
    codigo: str = "requisicao_invalida"

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem


class NaoAutenticadoError(ErroAplicacao):
    status_code = 401
    codigo = "nao_autenticado"


class ProibidoError(ErroAplicacao):
    status_code = 403
    codigo = "proibido"


class NaoEncontradoError(ErroAplicacao):
    status_code = 404
    codigo = "nao_encontrado"


class ConflitoError(ErroAplicacao):
    status_code = 409
    codigo = "conflito"


class RegraNegocioError(ErroAplicacao):
    status_code = 422
    codigo = "regra_de_negocio"
