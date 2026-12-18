import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from django.core.management.base import BaseCommand


def b64(dados):
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode()


class Command(BaseCommand):
    help = "Gera o par de chaves VAPID das notificações push. Copie as linhas para o .env."

    def handle(self, *args, **opts):
        chave = ec.generate_private_key(ec.SECP256R1())
        privada = chave.private_numbers().private_value.to_bytes(32, "big")
        publica = chave.public_key().public_bytes(serialization.Encoding.X962,
                                                  serialization.PublicFormat.UncompressedPoint)
        self.stdout.write(f"VAPID_PUBLIC_KEY={b64(publica)}")
        self.stdout.write(f"VAPID_PRIVATE_KEY={b64(privada)}")
        self.stderr.write("Guarde a chave privada só no .env (nunca no Git). Trocar as chaves invalida as inscrições.")
