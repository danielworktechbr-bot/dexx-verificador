import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verificador import (analisar, analisar_documento, extrair_de_texto,  # noqa: E402
                         _crc16)


def _pix(nome="FULANO DE TAL", valor="10.00", crc_ok=True):
    mai = "0014br.gov.bcb.pix" + "0113" + "+5511999999999"[:13]
    mai = f"26{len(mai):02d}{mai}"
    corpo = ("000201" + mai + "52040000" + "5303986"
             + f"54{len(valor):02d}{valor}" + "5802BR"
             + f"59{len(nome):02d}{nome}" + "6009SAO PAULO" + "62070503***"
             + "6304")
    return corpo + (_crc16(corpo) if crc_ok else "0000")


def test_dominio_oficial_sem_sinal_forte():
    r = analisar("https://www.nubank.com.br/conta")
    assert r.score < 30


def test_marca_fora_do_dominio_oficial():
    r = analisar("https://nubank-seguranca.xyz/login")
    assert r.score >= 60
    assert any("não é o domínio oficial" in m for m in r.motivos)


def test_encurtador_e_http():
    r = analisar("http://bit.ly/abc123")
    assert r.score >= 30


def test_ip_como_host():
    assert analisar("http://203.0.113.9/pix").score >= 60


def test_pix_copia_e_cola_valido_mostra_recebedor():
    r = analisar(_pix())
    assert r.tipo == "Pix copia e cola"
    assert r.detalhes["recebedor"] == "FULANO DE TAL"
    assert r.detalhes["valor"] == "10.00"
    assert r.score < 30


def test_pix_crc_adulterado():
    r = analisar(_pix(crc_ok=False))
    assert r.score >= 50
    assert any("CRC" in m for m in r.motivos)


def test_chave_aleatoria_avisa():
    r = analisar("123e4567-e89b-12d3-a456-426614174000")
    assert r.tipo == "chave Pix" and r.score == 20


def test_mensagem_com_urgencia():
    r = analisar("URGENTE: sua conta será bloqueada, pague a taxa agora")
    assert r.score >= 30


def test_vazio():
    assert analisar("").score == 0


def test_extrair_de_texto_print():
    texto = ("URGENTE pague R$ 1.250,00 pelo link "
             "https://nubank-seguranca.xyz/login ou chave "
             "123e4567-e89b-12d3-a456-426614174000")
    ex = extrair_de_texto(texto)
    assert ex["links"] == ["https://nubank-seguranca.xyz/login"]
    assert "123e4567-e89b-12d3-a456-426614174000" in ex["chaves_pix"]
    assert ex["valores"] == ["R$ 1.250,00"]


def test_documento_com_link_falso_risco_alto():
    r = analisar_documento(
        "Sua conta será bloqueada. Regularize agora em "
        "https://nubank-seguranca.xyz/login valor R$ 89,90")
    assert r.tipo == "print/PDF"
    assert r.score >= 60
    assert any("não é o domínio oficial" in m for m in r.motivos)
    assert any("R$ 89,90" in m for m in r.motivos)


def test_documento_pix_copia_e_cola_quebrado_em_linhas():
    codigo = _pix()
    quebrado = codigo[:40] + "\n" + codigo[40:90] + "\n" + codigo[90:]
    r = analisar_documento("Pague pelo Pix copia e cola:\n" + quebrado)
    assert r.detalhes["pix_copia_e_cola"] == [codigo]
    assert any("FULANO DE TAL" in m for m in r.motivos)
    assert r.score < 30


def test_documento_sem_nada_extraido_avisa():
    r = analisar_documento("foto da família no parque domingo")
    assert any("Não encontrei link" in m for m in r.motivos)
