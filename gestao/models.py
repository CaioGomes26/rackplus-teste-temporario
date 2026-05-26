from django.db import models

class Sala(models.Model):
    nome = models.CharField(max_length=50)
    localizacao = models.CharField(max_length=100)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nome']
        verbose_name = 'Sala'
        verbose_name_plural = 'Salas'
        
        constraints = [
            models.UniqueConstraint(
            fields=['nome', 'localizacao'],
            name='unique_sala_localizacao'
        )
    ]
    def __str__(self):
        return self.nome