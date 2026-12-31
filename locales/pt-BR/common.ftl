### Palavras que aparecem no bot e no Mini App. Texto simples, sem marcação.

retry = Tentar de novo
unknown = Desconhecido
artist-albums =
    { $count ->
        [one] { $count } álbum na biblioteca
       *[other] { $count } álbuns na biblioteca
    }
artist-similar = Artistas parecidos
album-count =
    { $count ->
        [one] { $count } álbum
       *[other] { $count } álbuns
    }
track-count =
    { $count ->
        [one] { $count } faixa
       *[other] { $count } faixas
    }
artist-count =
    { $count ->
        [one] { $count } artista
       *[other] { $count } artistas
    }
stats-lyrics = Letras: { $translated } traduzidas, { $synced } sincronizadas
stats-size = { $size } em disco
weekly-title = Álbum da semana
notify-lyrics = Pedidos do Mini App
notify-scans = Escaneamentos da biblioteca

## Problemas: por que algo foi recusado ou falhou. O final do id é o código
## do backend.

problem-auth_invalid = Não foi possível confirmar o acesso. Abra o Mini App de novo pelo Telegram; se não resolver, confira as configurações do servidor.
problem-user_not_allowed = Você não tem acesso ao Ownify
problem-not_owner = Isto pertence a outro usuário
problem-admin_only = Só um administrador pode fazer isso
problem-invitation_invalid = Este convite não vale mais. Peça outro.
problem-nothing_shared = Este link não leva a nada: a música pode ter sido excluída.
problem-user_not_found = Esta pessoa não tem mais acesso
problem-not_removable = Esta pessoa está no arquivo de configuração do servidor
problem-request_not_found = Esse pedido não existe
problem-track_not_found = Essa faixa não existe neste pedido
problem-lyrics_not_found = Não há letra salva para esta faixa
problem-lyrics_changed = A letra mudou nesse meio-tempo
problem-lyrics_busy = A letra desta faixa está sendo processada
problem-invalid_line = Este texto não pode ficar em uma linha da letra
problem-lyrics_edited = Esta letra foi corrigida à mão
problem-lyrics_not_written = Não foi possível gravar o arquivo da letra
problem-invalid_range = Pelo menos 5 segundos da faixa precisam ficar, e algo precisa sair
problem-track_changed = A faixa mudou nesse meio-tempo. Dê outra olhada nela.
problem-trim_failed = Não foi possível cortar a faixa. O arquivo continua como estava.
problem-invalid_term = Isto não pode ser um termo do glossário
problem-glossary_full = Este artista já tem o máximo de termos
problem-term_not_found = Esse termo não existe mais
problem-library_item_not_found = Isto não está na biblioteca
problem-artist_not_found = Esse artista não existe
problem-invalid_request = Há algo errado no pedido: confira e tente de novo
problem-invalid_setting = Este valor não é permitido
problem-already_running =
    { $what ->
        [lyrics] As letras já estão sendo processadas: espere terminar
        [audio] A análise de volume já está em andamento
        [request] Já existe um pedido igual em andamento
        [scan] A biblioteca já está sendo escaneada: o resultado chega em breve
       *[other] Isto já está em andamento
    }
problem-wrong_state = O pedido ainda está em andamento: espere terminar
problem-not_retryable = Só é possível repetir um pedido que falhou
problem-album_busy = Um pedido ainda está usando estes arquivos: espere terminar
problem-cleanup_running = A limpeza já está em andamento
problem-not_registered = O Ownify ainda não conhece estes arquivos. Escaneie a biblioteca e tente de novo
problem-no_tracks = Este pedido não tem faixas na biblioteca
problem-up_to_date = As letras já estão atualizadas
problem-translation_disabled = A tradução está desativada neste servidor
problem-weekly_album_disabled = O álbum da semana está desativado neste servidor
problem-rate_limited =
    { $seconds ->
        [one] Pedidos demais: tente de novo em { $seconds } segundo
       *[other] Pedidos demais: tente de novo em { $seconds } segundos
    }
problem-daily_limit = Seu limite diário de pedidos acabou: { $limit }. Tente amanhã.
problem-active_limit = Pedidos em andamento ao mesmo tempo: no máximo { $limit }. Espere um terminar.
problem-translation_limit = Seu limite de tradução de hoje acabou. Tente amanhã.
problem-navidrome_unavailable = A biblioteca de música (Navidrome) não responde. Tente mais tarde.
problem-not_ready = O Ownify ainda não está pronto. Tente de novo em um minuto.
problem-extension_unavailable = Este módulo não responde. Tente mais tarde.
problem-extension_refused = O módulo não pode fazer isso agora
problem-extension_timeout = O módulo demorou demais e a espera foi encerrada. Tente de novo.
problem-extension_failed = O módulo não conseguiu terminar. Os detalhes estão no registro dele.
problem-extension_not_permitted = O módulo não tem permissão para fazer isso
problem-llm_unavailable = Nenhum modelo de linguagem está configurado neste servidor
problem-llm_limit_reached = O limite diário do modelo de linguagem acabou. Tente amanhã.
problem-translation_paused = O orçamento do modelo para hoje acabou: nada é traduzido até amanhã
problem-no_answer = Não responde
problem-database_not_writable = Não dá para gravar no banco de dados: verifique o disco e as permissões
problem-navidrome_no_login = Nenhum login definido: NAVIDROME_USER e NAVIDROME_PASSWORD
problem-navidrome_login_rejected = O Navidrome não aceita o login da configuração
problem-llm_no_key = Nenhuma chave definida, então nada é traduzido: LLM_API_KEY
problem-llm_key_rejected = O modelo de linguagem não aceita a chave: verifique LLM_API_KEY
problem-llm_no_answer = O modelo de linguagem não responde
problem-budget_without_prices = Sem preços o orçamento não funciona: defina LLM_PRICE_INPUT e LLM_PRICE_OUTPUT
problem-lyrics_no_answer = Nenhum serviço de letras responde
problem-disk_low = O disco está quase cheio
problem-backup_missing = Não há backup dos últimos dois dias
problem-backup_unreadable = Não foi possível ler o último backup. Faça um novo e verifique o disco.
problem-offsite_no_answer = O serviço que envia as cópias não responde
problem-offsite_failed = Não foi possível enviar a última cópia. Os detalhes estão no log do servidor.
problem-unexpected = Algo deu errado. Os detalhes estão no log do servidor.
problem-unknown = Não funcionou: { $detail }

## Excluir da biblioteca

delete-button = Excluir
cancel-button = Cancelar
invitation-share = Aqui está seu acesso à minha biblioteca de música. Abra o link e toque em Iniciar.
share-button = Compartilhar
revoke-button = Cancelar convite
deletion-title = Excluir da biblioteca?
deletion-tracks = Faixas: { $count }
deletion-frees = Libera { $size }
deletion-shared = { $size } continuam ocupados: os mesmos arquivos são usados em outra pasta
deletion-unknown = Faixas que ficam porque o Ownify não conhece os arquivos: { $count }
deletion-others = Outra pessoa também pediu isto: some para as duas
deletion-final = Os arquivos são apagados do disco com as letras. Não dá para desfazer.
deletion-done = Faixas excluídas: { $count } · liberados { $size }
deletion-failed = Não foi possível excluir: { $titles }
deletion-mark = Excluído da biblioteca
lyrics-replace-question = Esta letra foi corrigida à mão. Uma nova busca a substitui, e as correções se perdem.
lyrics-replace-button = Substituir
lyrics-edited-left = Corrigidas à mão, mantidas como estão: { $count }
storage-title = Armazenamento
storage-free = { $free } livres de { $total }
disk-low-title = O disco está quase cheio

## Limites de uma pessoa

limit-requests = Pedidos por dia
limit-active = Pedidos simultâneos
limit-tokens = Tokens de tradução por dia
limit-budget = Orçamento diário do modelo
limit-none = sem limite

## What works and what is not set up; a check is named by the last word of its id

checks-title = Verificação da configuração
checks-all-good = Tudo está configurado
checks-problems = Problemas: { $count }
# A service nobody switched on
checks-off = desativado
check-bot = Bot do Telegram
check-database = Banco de dados
check-translation = Tradução
check-lyrics = Busca de letras
check-disk = Espaço em disco
check-backups = Backups
# Copies of the backups in the cloud or on another computer
check-offsite = Cópias fora deste computador

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = Modelo de linguagem
usage-today = Hoje
usage-week = Esta semana
usage-month = Este mês
# How often the language model was asked
usage-calls = Chamadas: { $count }
usage-tokens = Tokens: { $count }
usage-everyone = Todos
usage-budget = Orçamento de hoje: { $spent } de { $budget }
usage-no-prices = O custo aparece quando LLM_PRICE_INPUT e LLM_PRICE_OUTPUT estão definidos no servidor.
usage-by-person = Por pessoa neste mês
usage-by-module = Por módulo neste mês
usage-by-model = Por modelo neste mês
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = Cerca de { $tokens } tokens

## Long silence at the ends of tracks

silence-at-start = Silêncio no início: { $length }
silence-at-end = Silêncio no fim: { $length }
silence-trim-button = Cortar
silence-leave-button = Deixar

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = Dispositivos
# Under the title
devices-hint = Onde você entrou fora do Telegram
# Instead of the list
devices-none = Você não entrou em nenhum lugar fora do Telegram.
# $date: "Jan 10, 2026"
device-last-used = Último uso: { $date }
# Shows a code that is typed on the new device
device-add-button = Adicionar dispositivo
# Ends the session on a device; also on the page of the browser itself
device-end-button = Sair
# $name: "Firefox on Linux"
device-end-question = Sair neste dispositivo: { $name }?
# Under the code
device-code-hint = Abra o Ownify no novo dispositivo e digite este código lá. Ele funciona uma vez, por 10 minutos. Não o passe a ninguém: ele abre a sua conta.
# Signing in on a device
problem-code_invalid = Este código está errado, já foi usado ou expirou. Peça um novo.
problem-too_many_devices = Você já tem o máximo de dispositivos. Saia primeiro em um deles.
# HTTPS is the encrypted way to open a site
problem-insecure_address = No navegador só dá para entrar por HTTPS. Abra o Ownify pelo endereço que começa com https://
problem-telegram_only = Isto só funciona no Telegram
problem-device_not_found = Este dispositivo já saiu
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = Isto não veio de uma página do Ownify. Recarregue a página e tente de novo.
# $name: "Firefox on Linux"
device-ended = Dispositivo desconectado: { $name }
