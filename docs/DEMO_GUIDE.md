# Demonstração local

Execute docker compose up --build -d --wait e acesse http://localhost:3001. O painel fica em http://localhost:3000 e o Swagger em http://localhost:8000/docs.

- **Usar câmera ou documento** abre o widget com uma sessão real da API. Para testar OCR, use um arquivo sintético de apps/api/tests/fixtures. O modelo faz leitura em CPU. Uma selfie é opcional para comparação experimental.
- **Aprovação**, **Reprovação**, **Inconclusivo** e **Sessão expirada** usam evidências sintéticas declaradas para demonstrar o motor e as respostas. Esses cenários não medem a acurácia dos modelos.
- Em caso de aprovação, o servidor valida e consome o comprovante uma vez e só então retorna a mensagem protegida.
- O painel administrativo usa DASHBOARD_ADMIN_KEY. O valor de desenvolvimento do Compose consta em docker-compose.yml. Use configuração própria fora do laboratório.

Para executar os testes de navegação, instale o Chromium do Playwright com pnpm exec playwright install chromium e rode pnpm test:e2e com o Compose em execução.

