# Integração experimental

1. Cadastre a aplicação no painel. Configure as origens completas permitidas e guarde a API Key no servidor da aplicação cliente.
2. O servidor cliente faz POST em /api/v1/verificacoes com X-API-Key e JSON contendo origin. Entregue somente sessionToken ao navegador.
3. Carregue o bundle do SDK e abra o modal. O token temporário fica em memória. A câmera depende da permissão do navegador e de um contexto seguro.
4. Ao receber o callback, o servidor cliente consulta o resultado. Se aprovado, solicita o comprovante com a API Key e o valida antes de retornar o conteúdo protegido.

~~~html
<script src="http://localhost:3000/sdk/age-verification.js"></script>
<script>
  function openVerification(sessionToken) {
    AgeVerification.start({
      sessionToken,
      baseUrl: "http://localhost:8000",
      onComplete: ({ result, reason }) => {
        // Send the verification identifier to your own backend for server-side gating.
      },
      onError: ({ message }) => console.error(message)
    });
  }
</script>
~~~

O comprovante é limitado à aplicação destinatária e consumido uma só vez. O servidor cliente envia o JWT a POST /api/v1/comprovantes/validar, com X-API-Key, para validar assinatura, emissor, audiência, expiração, resultado e jti e registrar o consumo de forma atômica. O endpoint GET /api/v1/comprovantes/chave-publica também fornece a chave pública PEM para validação independente. Apenas validar a assinatura localmente não registra o consumo.

Para origens adicionais, inclua-as na configuração CORS da API e no registro da aplicação. O Compose publicado neste projeto atende apenas no loopback. Fora do ambiente local, a API requer chave de assinatura PEM montada como segredo e uma chave administrativa própria. O sandbox usa uma chave RSA efêmera em desenvolvimento. Reiniciar a API invalida os comprovantes emitidos com a chave anterior.

