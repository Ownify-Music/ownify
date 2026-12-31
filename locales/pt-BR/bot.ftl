### Mensagens do bot do Telegram. HTML do Telegram: só <b>, <i> e <code>;
### os sinais "<", ">" e "&" fora da marcação são escritos &lt; &gt; &amp;

bot-description =
    🎵 O Ownify cuida da sua própria biblioteca de música: letras sincronizadas com tradução, volume uniforme e uma biblioteca prática no Mini App.

    É um bot privado: só responde a quem o dono liberou.
bot-short-description = Sua biblioteca de música: letras sincronizadas, tradução e volume uniforme.

start-text =
    🎵 <b>Boas-vindas ao Ownify!</b>

    O Ownify cuida da sua biblioteca de música: letras sincronizadas e sua tradução, volume uniforme e uma biblioteca prática no Mini App.

help-text =
    📖 <b>Comandos:</b>
    /start — mensagem de boas-vindas
    /help — esta ajuda
    /library — abrir a biblioteca no Mini App
    /artist <code>nome</code> — sobre um artista
    /status — status do seu último pedido
    /status <code>id</code> — status de um pedido específico
    /history — seus pedidos; <code>/history kino</code> encontra um deles
    /queue — o que está em andamento para todos
    /retranslate <code>id</code> [force] [lang:xx] — processar de novo as letras de um pedido
    /lyrics <code>id</code> <code>faixa</code> — ver a letra de uma faixa
    /retrylyrics <code>id</code> <code>faixa</code> — traduzir de novo uma única faixa
    /scan — adicionar as pastas novas da biblioteca
    /stats — a biblioteca em números
    /coverage — quanto da biblioteca tem letra
    /cost — quanto custa o modelo de linguagem
    /settings — seus ajustes de tradução, idioma e tema
    /devices — navegadores e programas em que você entrou

    🎶 Para adicionar música, coloque-a na pasta da biblioteca e envie /scan (ou espere o próximo escaneamento).

invitation-accepted = 👋 Agora você tem acesso.
invitation-known = Você já tem acesso: o link ainda serve para outra pessoa.
invitation-text =
    🔗 <b>Convite</b>

    { $link }

    Uma pessoa pode usar este link até { $date }. Ele não será mostrado de novo.
invitation-revoked = 🔗 Convite cancelado: o link não funciona mais.
help-invite = 🔗 /invite — um link que dá acesso a mais uma pessoa (você é administrador)
help-doctor = 🩺 /doctor — o que funciona e o que falta configurar

## Respostas que qualquer comando pode dar

unknown-message = 🤔 Não entendi esta mensagem. Veja o que eu sei fazer: /help
backend-down = 🛠 O servidor está indisponível. Tente mais tarde.
unexpected-error = 💥 Erro inesperado. Ele foi registrado no log.
invalid-selection-alert = Seleção inválida
something-wrong-alert = Algo deu errado
button-expired-alert = Este botão não funciona mais
unknown-error = Erro desconhecido
list-separator = { ", " }
and-more = …e mais { $count }

## Menu de comandos no Telegram

start-command = Mensagem de boas-vindas
help-command = Ajuda e sintaxe dos comandos
library-command = Abrir a biblioteca no Mini App
artist-command = &lt;nome&gt; — sobre um artista
status-command = [id] — status do pedido (sem id, o último)
history-command = Seus pedidos recentes
queue-command = O que está em andamento para todos
scan-command = Adicionar as pastas novas da biblioteca
stats-command = Estatísticas da biblioteca
coverage-command = Quanto da biblioteca tem letra
cost-command = Quanto custa o modelo de linguagem
doctor-command = O que funciona e o que falta configurar
retranslate-command = &lt;id&gt; [force] [lang:xx] — reprocessar as letras
lyrics-command = &lt;id&gt; &lt;faixa&gt; — ver a letra de uma faixa
retrylyrics-command = &lt;id&gt; &lt;faixa&gt; — traduzir uma faixa de novo
settings-command = Tradução, idioma e tema

## O Mini App

library-menu-button = 📚 Biblioteca
library-open = 📚 Sua biblioteca, bem à vista. Toque abaixo para abrir o Mini App.
library-open-button = 📚 Abrir a biblioteca
library-not-configured = 🛠 O Mini App não está configurado. Defina MINI_APP_URL no .env do servidor.

## Artista: /artist

artist-button = 🎤 Sobre o artista
artist-looking-up = 🎤 Buscando informações do artista…
artist-unknown = Ainda não se sabe nada sobre este artista.
artist-open-button = 📚 Abrir na biblioteca
remote-open-button = 📱 Abrir
remote-more-button = 🧩 Mais
remote-started-alert = 🧩 Iniciado. O resultado chegará em uma mensagem.
remote-settings-text = Toque em um valor para mudá-lo.
artist-usage-name = nome

## Estatísticas da biblioteca: /stats

stats-title = 📚 Sua biblioteca
stats-catalog-down = ⚠️ O Navidrome não respondeu: sem álbuns e gêneros por enquanto
weekly-hint = Que tal ouvir?
night-title = 🌙 <b>Durante o silêncio</b>

clearcache-title = 🧹 O que o servidor guarda
clearcache-lyrics-hint = As letras encontradas na internet. Sem elas, a próxima busca consultará os serviços de letras de novo.
clearcache-translations-hint = As traduções prontas. Sem elas, as mesmas músicas serão pagas de novo.
clearcache-lyrics-button = Limpar letras
clearcache-translations-button = Limpar traduções
clearcache-done =
    🧹 { $count ->
        [one] { $count } item removido
        [many] { $count } de itens removidos
       *[other] { $count } itens removidos
    }

## Escaneamento da biblioteca

scan-started = 🔎 Escaneando a biblioteca… Eu aviso o que encontrar.
scan-nothing-new = 📚 Escaneamento da biblioteca: nada de novo.
scan-added =
    { $count ->
        [one] 📚 Escaneamento da biblioteca: { $count } pasta nova adicionada.
       *[other] 📚 Escaneamento da biblioteca: { $count } pastas novas adicionadas.
    }
scan-single-track = Faixa avulsa
scan-next = 🔎 Agora vêm as letras e o volume de cada uma.
scan-settling =
    { $count ->
        [one] ⏳ { $count } pasta ainda está sendo copiada: ela entra no próximo escaneamento.
       *[other] ⏳ { $count } pastas ainda estão sendo copiadas: elas entram no próximo escaneamento.
    }
scan-finished =
    { $count ->
        [one] ✅ Escaneamento da biblioteca concluído: { $count } pasta pronta, com letras e volume processados.
       *[other] ✅ Escaneamento da biblioteca concluído: { $count } pastas prontas, com letras e volume processados.
    }
scan-failed = ⚠️ Com erro: { $count }. Veja em /history.
inbox-title = 📥 Importação concluída
inbox-nothing-new = 📥 Importação concluída: nada de novo
inbox-tracks = Faixas novas: { $count }
inbox-present = Já estavam na biblioteca: { $count }
inbox-left = ⚠️ Deixados de fora: { $count }. O Mini App mostra o motivo.
inbox-stopped-cancelled = ⏹ A importação foi interrompida.
inbox-stopped-disk-full = ⚠️ A importação parou: o disco está quase cheio.
inbox-stopped-failed = ⚠️ A importação parou por causa de um erro.

## Pedidos: /status e /history

status-queued = Na fila
status-queued-emoji = ⏳
status-importing = Importando
status-importing-emoji = 📚
status-imported = Importado, processando as letras
status-imported-emoji = 📥
status-processing_lyrics = Processando as letras
status-processing_lyrics-emoji = 📝
status-completed = Concluído
status-completed-emoji = ✅
status-completed_partial = Concluído em parte
status-completed_partial-emoji = ✅
status-failed = Falhou
status-failed-emoji = ❌
status-cancelled = Cancelado
status-cancelled-emoji = 🚫
request-status = ℹ️ Status: { $status }
request-status-usage = Uso: <code>/status</code> — seu último pedido, ou <code>/status &lt;id do pedido&gt;</code> — o identificador de 32 caracteres que aparece no cartão do pedido.
no-requests = 📭 Você ainda não tem pedidos.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = Nada encontrado.
history-page = Página { $page } de { $pages }
queue-title = ⏳ <b>Em andamento para todos</b>
queue-empty = ✅ Nada em andamento agora.
queue-percent = { $percent }%
queue-own = 👤 você
queue-more = … e mais { $count }

## Shared links

shared-gone = Não está na biblioteca no momento.
shared-request-button = ➕ Pedir
shared-requested = ⏳ Pedido aceito.
retry-button = 🔁 Tentar de novo
retry-started = 🔁 Tentando de novo…
status-delete-button = 🗑 Excluir da biblioteca
deletion-ask-again = Esta pergunta é antiga: confira de novo
request-failed = ❌ O pedido falhou em <i>{ $stage }</i>: { $error }
lossy-format = ⚠️ Formato com perdas: { $format }
lossy-format-unknown = ⚠️ Formato com perdas

## Letra de uma faixa: o que aconteceu com ela

lyrics-status-pending = pendente
lyrics-status-not_found = letra não encontrada
lyrics-status-translated = traduzida
lyrics-status-translated_low_quality = traduzida em parte
lyrics-status-failed = erro
lyrics-status-instrumental = instrumental
lyrics-status-untranslated = não traduzida

## Processamento das letras

lyrics-started =
    { $count ->
        [one] 🔎 Buscando e traduzindo as letras: <b>{ $artist } — { $title }</b> <i>({ $count } faixa)</i>
       *[other] 🔎 Buscando e traduzindo as letras: <b>{ $artist } — { $title }</b> <i>({ $count } faixas)</i>
    }
retranslation-complete = 🔄 A nova tradução está pronta.
lyrics-saved =
    { $count ->
        [one] ✅ <b>{ $artist } — { $title }</b>: { $count } faixa salva ({ $details })
       *[other] ✅ <b>{ $artist } — { $title }</b>: { $count } faixas salvas ({ $details })
    }
lyrics-kind-synced = letra sincronizada
lyrics-kind-plain = letra sem sincronização
lyrics-kind-mixed = { $synced } com letra sincronizada, { $plain } sem sincronização
lyrics-count-instrumental =
    { $count ->
        [one] { $count } instrumental
       *[other] { $count } instrumentais
    }
lyrics-count-translated = { $count } com tradução
lyrics-all-translated = com tradução
lyrics-problems = ⚠️ { $not_found } sem letra, { $failed } com erro
lyrics-problems-partial = ⚠️ { $not_found } sem letra, { $failed } com erro, { $partial } com tradução parcial
lyrics-missing-tracks =
    { $count ->
        [one] ⚠️ Falta { $count } faixa do álbum
       *[other] ⚠️ Faltam { $count } faixas do álbum
    }
lyrics-untranslated = 🌐 { $count } sem tradução: a letra original foi salva
translate-tracks-button =
    { $count ->
        [one] 🌐 Traduzir ({ $count } faixa)
       *[other] 🌐 Traduzir ({ $count } faixas)
    }
lyrics-track-retried =
    🔄 Faixa { $number } traduzida de novo: { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate

command-usage =
    Uso: { $usage }

    Exemplo: { $example }
command-usage-examples =
    Uso: { $usage }

    Exemplos:
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    Status: { $status } · Idioma: { $language }
lyrics-unknown = desconhecido
lyrics-truncated = ⋯ texto cortado
lyrics-retry-started = 🔄 Traduzindo de novo a faixa { $number } de <code>{ $id }</code>. Eu aviso quando estiver pronta.
retranslate-started =
    { $count ->
        [one] 🔄 Nova tradução iniciada para <code>{ $id }</code>: { $count } faixa na fila (já em dia: { $skipped }). Eu aviso quando estiver pronta.
       *[other] 🔄 Nova tradução iniciada para <code>{ $id }</code>: { $count } faixas na fila (já em dia: { $skipped }). Eu aviso quando estiver pronta.
    }
choose-language = 🌐 Escolha o idioma da tradução:
retranslate-all-button = ⚡ Traduzir tudo de novo

## /settings

settings-title = ⚙️ <b>Ajustes</b>
settings-default-mark = <i>padrão</i>
settings-translation =
    { $value ->
        [manual] 🌐 Tradução: manual (botão “🌐 Traduzir”)
        [off] 🌐 Tradução: desativada
       *[auto] 🌐 Tradução: automática
    }
settings-translation-locked = 🌐 Tradução: desativada — { $reason }
settings-language = 🗣 Idioma: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 Letras: original + tradução
       *[translated] 📝 Letras: só tradução
    }
settings-romanize =
    { $value ->
        [on] 🈁 Romanizar CJK: sim
       *[off] 🈁 Romanizar CJK: não
    }
settings-quiet = 🌙 Horário de silêncio: { $hours }
settings-quiet-off = desativado
settings-interface = 🌍 Interface: { $language }
settings-interface-follows = <i>igual ao Telegram</i>
settings-theme =
    { $value ->
        [light] 🎨 Tema do Mini App: claro
        [dark] 🎨 Tema do Mini App: escuro
       *[system] 🎨 Tema do Mini App: igual ao do aparelho
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 Usar tradução manual
       *[auto] 🌐 Usar tradução automática
    }
settings-language-button = 🗣 Idioma
settings-mode-button = 📝 Letras
settings-messages-button = 🔔 Mensagens
settings-romanize-button =
    { $target ->
        [on] 🈁 Romanizar: sim
       *[off] 🈁 Romanizar: não
    }
settings-interface-button = 🌍 Interface
settings-interface-telegram-button = Igual ao Telegram
settings-default-button = ↩️ Padrão
settings-back-button = ‹ Voltar
settings-saved-alert = ✅ Salvo
settings-language-menu =
    🗣 <b>Idioma da tradução</b>
    Escolha um abaixo ou envie <code>/settings language xx</code> com qualquer código de duas letras.
settings-language-usage = Uso: <code>/settings language xx</code> — um código de idioma de duas letras, por exemplo <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>Letras</b>
    Só a tradução ou cada linha original com sua tradução?
settings-mode-translated-button = Só tradução
settings-mode-bilingual-button = Original + tradução
settings-messages-menu =
    🔔 <b>Mensagens</b>
    Toque em um tipo para ativar ou desativar. Perguntas e falhas chegam sempre.

    🌙 No horário de silêncio só chegam perguntas, sem som. O resto vem em uma única mensagem de manhã. O horário é o do servidor.
settings-interface-menu =
    🌍 <b>Interface</b>
    O idioma do bot e do Mini App, e o tema do Mini App.
settings-interface-machine = * tradução automática: algumas frases podem soar estranhas
settings-theme-system-button = 📱 Igual ao do aparelho
settings-theme-light-button = ☀️ Claro
settings-theme-dark-button = 🌙 Escuro
server-button = 🛠 Servidor
server-title =
    🛠 <b>Servidor</b>
    Estas configurações valem para todos.
server-translation =
    { $value ->
        [on] 🌐 Tradução: ligada
       *[off] 🌐 Tradução: desligada
    }
server-translation-button =
    { $target ->
        [on] 🌐 Ligar a tradução
       *[off] 🌐 Desligar a tradução
    }
server-defaults-title = Enquanto a pessoa não escolher:
server-language-as-interface = como a interface
server-language-menu =
    🗣 <b>Idioma da tradução</b>
    Para quem não escolheu um.
server-interface-menu =
    🌍 <b>Interface</b>
    Para quem usa o Telegram em um idioma que o Ownify não tem.
server-limits-button = 🚦 Limites
server-limits-menu =
    🚦 <b>Limites</b>
    Para todos, menos administradores.
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = Para o servidor inteiro:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>Letras da biblioteca</b>
coverage-synced = Sincronizadas
# Lyrics without a time for the lines
coverage-plain = Sem sincronia
coverage-instrumental = Instrumentais
coverage-missing = Sem letra
coverage-translated = Traduzidas
# Above the names of the lyrics services
coverage-providers = De onde vieram
coverage-empty = Ainda não há faixas para contar.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>{ $percent }% do orçamento de hoje do modelo de linguagem foi gasto</b>: { $spent } de { $budget }
budget-spent = 💸 <b>O orçamento de hoje do modelo de linguagem acabou</b>: { $spent } de { $budget }. As letras novas ficam no original até amanhã.
service-degraded = 🔴 <b>{ $name }</b>: não funciona
service-recovered = 🟢 <b>{ $name }</b>: voltou a funcionar
service-was-down = Fora do ar: { $minutes } min

## Long silence was found

silence-title = Silêncio longo
silence-question = Cortar? A música não muda, mas o que for cortado não volta.
silence-working = Cortando…
silence-trimmed = Pronto: { $length } a menos de silêncio
silence-failed = Não foi possível cortar: { $titles }
silence-left = O silêncio fica. Não vamos perguntar de novo.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Onde você entrou fora do Telegram
# Answer in a group
devices-private = 🔐 Os dispositivos só aparecem em uma conversa privada comigo.
# Above the code
device-code-title = Código para um novo dispositivo
# Of the server, or of the new device: "192.0.2.1"
device-address = Endereço: { $address }
# Replaces the message with the code
device-code-gone = 🔑 O código que estava aqui não funciona mais. Um novo: /devices
device-signed-in = Entrada em um novo dispositivo
# Signs the new device out
device-not-me-button = Não fui eu
# To an administrator. $count is at least 100
device-codes-guessed = Alguém está testando códigos de entrada: { $count } errados em poucos minutos. Assim não dá para adivinhar nenhum, mas, se continuar, veja quem acessa o seu servidor.
