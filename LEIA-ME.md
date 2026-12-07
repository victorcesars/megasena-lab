# Mega-Sena Lab automático

## Passo a passo (uma vez só, ~5 minutos)
1. Crie uma conta em github.com (grátis) e um repositório **público** novo, por exemplo `megasena-lab`.
2. Clique em **Add file > Upload files** e envie TODOS os arquivos desta pasta, incluindo a pasta `.github`
   (se o navegador não enviar a pasta oculta, crie manualmente o arquivo `.github/workflows/atualizar.yml`
   com **Add file > Create new file** e cole o conteúdo).
3. Vá em **Settings > Pages**, em *Source* escolha **Deploy from a branch**, branch `main`, pasta `/ (root)`, e salve.
4. Vá na aba **Actions**, abra **Atualizar Mega-Sena** e clique em **Run workflow**.
   A primeira execução baixa ~3 mil concursos e pode levar de 10 a 60 minutos.
5. Quando terminar, abra `https://SEU-USUARIO.github.io/megasena-lab/` no celular.
   Dica: adicione à tela inicial.

Depois disso o GitHub atualiza sozinho todo dia.

## Se a execução falhar
A API da Caixa às vezes bloqueia servidores em nuvem. Rode `python megasena_analise.py` no seu PC,
envie o `megasena_cache.json` gerado para o repositório (Add file > Upload files) e a página passa a usar esse arquivo.
O workflow continua tentando atualizar a partir dele.
