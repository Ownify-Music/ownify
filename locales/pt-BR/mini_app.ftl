### Telas do Mini App. Texto simples; uma tag como <link>…</link> marca a parte
### que a tela transforma em elemento e é mantida na tradução.

## Erros

error-unreachable = O Ownify não está respondendo. Tente de novo.
error-session-expired = A sessão expirou. Abra o app de novo pelo Telegram.
error-unexpected = Algo deu errado. Tente de novo.

## Etiquetas nas capas (no máximo duas palavras curtas)

cover-hi-res = Hi-Res
cover-lossy = Com perdas

## Página que não existe

not-found-title = Página não encontrada
not-found-hint = Esta parte do app está desativada no servidor ou o link é antigo.
not-found-home-button = Ir para o início

## Navegação

nav-home = Início
nav-library = Biblioteca
nav-search = Buscar
nav-queue = Fila
nav-settings = Ajustes

nav-more = Mais

nav-label = Páginas do app
nav-back = Voltar

nav-queue-waiting =
    { $count ->
        [one] { $count } pedido espera sua resposta
       *[other] { $count } pedidos esperam sua resposta
    }

## Em vários lugares

open = Abrir
close = Fechar

more-actions = Mais ações
remote-actions-button = Mais
remote-done = Pronto: { $action }
load-more-button = Carregar mais
clear-filters-button = Limpar filtros
select-button = Selecionar
selection-count = Selecionados: { $count }
names-more = e mais { $count }
picker-search = Buscar
picker-nothing = Nada encontrado
search-clear = Limpar a busca

setting-default = padrão
setting-reset-button = Restaurar padrão

step-of = { $step } de { $count } · { $name }

## Status de um pedido, em uma etiqueta pequena

request-status-queued = Na fila
request-status-importing = Importando
request-status-imported = Importado
request-status-processing_lyrics = Letras
request-status-completed = Concluído

request-status-completed_partial = Parcial
request-status-failed = Falhou
request-status-cancelled = Cancelado

## Letra de uma faixa, em uma etiqueta pequena

lyrics-chip-translated = Traduzida
lyrics-chip-translated_low_quality = Traduzida em parte

lyrics-chip-untranslated = Só original
lyrics-chip-instrumental = Instrumental
lyrics-chip-not_found = Sem letra
lyrics-chip-pending = Pendente
lyrics-chip-failed = Erro

lyrics-synced = sincronizada

track-not-requested = não pedida

## Letras: o que dá para fazer

lyrics-translate-button =
    { $count ->
        [one] Traduzir { $count } faixa
       *[other] Traduzir { $count } faixas
    }
lyrics-language-title = Traduzir para
lyrics-retry-button = Buscar letras de novo
lyrics-retry-hint = Busca de novo as letras que não foram encontradas e traduz o que ainda não tem uma boa tradução.
lyrics-replace-title = Substituir a letra corrigida?
lyrics-edited-chip = Editada
lyrics-edit-hint = Toque em uma linha para corrigi-la
lyrics-line-original = Original
lyrics-line-translation = Tradução
lyrics-line-text = Texto
lyrics-line-saved = Linha salva
lyrics-line-conflict = A letra mudou nesse meio-tempo. A linha agora é:
save-button = Salvar
discard-button = Descartar
discard-title = Sair sem salvar?
discard-hint = O texto digitado será perdido.
lyrics-retranslate-button = Traduzir de novo…
lyrics-retranslate-hint = Traduz de novo todas as faixas, para qualquer idioma.
lyrics-run-started =
    { $count ->
        [one] Processando a letra de { $count } faixa
       *[other] Processando as letras de { $count } faixas
    }

## Arquivos de um álbum

album-gapless = Álbum sem pausas

album-not-continuous = Com pausas

## Início

home-greeting = Oi, { $name }!

stat-artists =
    { $count ->
        [one] artista
       *[other] artistas
    }
stat-albums =
    { $count ->
        [one] álbum
       *[other] álbuns
    }
stat-tracks =
    { $count ->
        [one] faixa
       *[other] faixas
    }
home-library-unavailable = As estatísticas da biblioteca estão indisponíveis
home-library-unavailable-hint = O Navidrome não respondeu. Os pedidos e os ajustes continuam funcionando.
home-in-progress = Em andamento
home-open-queue = Abrir a fila
home-weekly-open = Ouvir de novo
home-newest = Álbuns mais recentes
home-all-albums = Todos os álbuns

## Biblioteca

library-title = Biblioteca

library-views = O que mostrar
library-albums = Álbuns
library-artists = Artistas
library-empty-title = Sua biblioteca está vazia
library-empty-hint = Coloque álbuns na pasta de música do servidor e depois escaneie a biblioteca.
scan-button = Escanear biblioteca
scan-running-button = Escaneando…
library-scan-added =
    { $count ->
        [one] { $count } pasta nova adicionada: agora vêm as letras e o volume.
       *[other] { $count } pastas novas adicionadas: agora vêm as letras e o volume.
    }
library-scan-nothing-new = Nada de novo na pasta da biblioteca.
library-scan-settling =
    { $count ->
        [one] { $count } pasta ainda está sendo copiada: escaneie de novo mais tarde.
       *[other] { $count } pastas ainda estão sendo copiadas: escaneie de novo mais tarde.
    }

album-order = Ordem dos álbuns
album-order-newest = Mais recentes
album-order-recent = Ouvidos há pouco

album-order-frequent = Mais ouvidos
album-order-random = Aleatório
album-order-by-name = A–Z

genre-filter = Gênero
genre-any = Qualquer gênero

quality-filter = Formato
quality-any = Qualquer formato
quality-hires = Hi-Res
quality-lossless = Sem perdas
quality-lossy = Com perdas
albums-none-match = Nenhum álbum encontrado
albums-none-played = Você ainda não ouviu nada
albums-none-played-hint = Os álbuns aparecem aqui quando o player informa ao Navidrome o que você ouviu, com a mesma conta usada pelo Ownify.

artists-index = Artistas por letra

## Artista

artist-in-library = Na sua biblioteca
artist-empty = Ainda não há nada deste artista
artist-about = Sobre este artista
artist-genres-source = Gêneros: { $source }
artist-library-chip = Na biblioteca
show-more-button = Mostrar mais
show-less-button = Mostrar menos

## Álbum

album-label = Álbum
album-disc = Disco { $number }
album-lyrics-title = Letras
album-lyrics-untranslated =
    { $count ->
        [one] { $count } faixa só tem a letra original
       *[other] { $count } faixas só têm a letra original
    }
album-lyrics-missing =
    { $count ->
        [one] { $count } faixa sem letra
       *[other] { $count } faixas sem letra
    }
album-lyrics-complete = Não falta nada aqui.
album-from-request = Do seu pedido
album-from-scan = Encontrado ao escanear a biblioteca
album-open-request = Abrir o pedido
delete-album-button = Excluir álbum…
delete-track-button = Excluir faixa…

## Busca

search-field = Busque na sua biblioteca

search-field-links = Artista, álbum, música ou link
search-button = Buscar
search-send-link-button = Enviar link
search-too-short = Digite pelo menos { $min } caracteres.
search-too-long = A busca aceita no máximo { $max } caracteres.
search-in-library = Na sua biblioteca
search-none-in-library = Nada na sua biblioteca.

search-kind-artist = Artista
search-kind-song = Música
search-empty-title = Busque na sua biblioteca
search-empty-hint = Encontre artistas, álbuns e músicas que você já tem.
search-link-hint = Links não são buscados: digite um artista, um álbum ou uma música.

## Fila e histórico

queue-views = Pedidos a mostrar
queue-active = Ativos
queue-everyone = Todos
queue-history = Histórico
queue-empty-title = Nada em andamento
queue-empty-hint = Importações e processamentos de letras aparecem aqui.
queue-everyone-empty = Os pedidos de todos que usam o servidor aparecem aqui.
queue-somebody = Alguém
queue-recent = Concluídos há pouco
queue-all-history = Todo o histórico
queue-select = Escolha um pedido
history-field = Artista ou título, em qualquer alfabeto

history-filter = Status
history-any-status = Qualquer status
history-none-match = Nenhum pedido encontrado
history-empty-title = Ainda não há pedidos

## Pedido

request-kind-album = Álbum
request-kind-track = Faixa
request-kind-playlist = Playlist
request-kind-scan = Escaneamento da biblioteca
request-open-album-button = Abrir na biblioteca
share-title = Compartilhar
share-hint = Só quem tem acesso a este servidor pode abrir o link.
request-retried = O pedido foi enviado de novo
request-no-tracks = As faixas vão aparecer aqui quando estiverem na biblioteca.

## Som de uma faixa, como foi medido

sound-loudness = Volume
sound-track-gain = Ganho da faixa
sound-album-gain = Ganho do álbum
sound-peak = Pico

sound-padding = Atraso / preenchimento

sound-silence = Silêncio, ms
sound-not-analyzed = O volume ainda não foi medido.
sound-range = Faixa de volume
sound-bit-depth = Profundidade de bits
sound-sample-rate = Taxa de amostragem
sound-bitrate = Taxa de bits
sound-bits = { $value } bits
sound-khz = { $value } kHz
sound-kbps = { $value } kbps

## A track of the library

track-position = Faixa { $number }
track-position-disc = Faixa { $number } · disco { $disc }
track-sound-title = Som
track-sound-analyzed = Analisado
track-sound-pending = Análise pendente
track-sound-unknown = Não analisado
track-sound-pending-hint = O arquivo é analisado logo depois de chegar.
track-sound-unknown-hint = A varredura da biblioteca ainda não encontrou este álbum.
track-gain-hint = Um player com ReplayGain aumenta ou diminui o volume nesta medida, para que toda a música soe igualmente alta.
track-lyrics-all = Mostrar o texto inteiro
track-similar-title = Faixas parecidas
track-similar-source = Com base nos dados do ListenBrainz
track-in-library = Na biblioteca
track-in-queue = Na fila

## Ajustes

settings-group-messages = Notificações
notify-lyrics-hint = Quando o que você pediu aqui fica pronto. Pedidos feitos no chat sempre são respondidos lá.
notify-scans-hint = O que o escaneamento periódico encontrou e silêncios longos nas faixas
quiet-title = Horário de silêncio
quiet-hint = No horário de silêncio só chegam perguntas, sem som. O resto vem em uma única mensagem de manhã. O horário é o do servidor.
quiet-from = Das
quiet-to = Até as
settings-weekly-hint = Uma vez por semana, uma mensagem silenciosa sobre um álbum que você talvez tenha esquecido
settings-group-interface = Interface
settings-interface-language = Idioma da interface
settings-interface-language-hint = O app e o bot

settings-as-in-telegram = Igual ao Telegram

settings-machine-translated = tradução automática
settings-look = Tema

theme-system = Sistema
theme-light = Claro
theme-dark = Escuro
settings-group-lyrics = Letras
settings-translate = Tradução
settings-translate-hint = Manual: as letras ficam no idioma original até você tocar em “Traduzir”.
translate-auto = Automática
translate-manual = Manual
settings-lyrics-language = Idioma das letras
settings-lyrics-language-hint = As letras são traduzidas para este idioma

glossary-title = Glossário
glossary-about = Palavras de um artista que são sempre traduzidas do mesmo jeito
glossary-lead = Estes termos são sempre traduzidos do mesmo jeito para este artista. Todos neste servidor os compartilham.
glossary-artist = Artista
glossary-choose = Escolher artista
glossary-terms = Termos: { $count }
glossary-empty = Ainda não há termos.
glossary-empty-hint = Vale a pena adicionar nomes, lugares e imagens recorrentes.
glossary-add-button = Adicionar termo
glossary-add-line = Ao glossário
glossary-note = Nota (opcional)
glossary-note-example = tratamento informal
glossary-saved = Termo salvo
glossary-affected = Músicas traduzidas que o contêm: { $count }. Traduza os álbuns de novo para aplicá-lo.
glossary-hints-title = Traduzido de formas diferentes
glossary-hints-lead = Estas linhas aparecem em várias músicas. Toque em uma para torná-la um termo.
glossary-delete-title = Excluir este termo?
glossary-delete-hint = As traduções feitas com ele continuam como estão.

storage-area-library = Biblioteca
storage-area-backups = Backups
storage-area-import = Aguardando importação
storage-area-cleanable = Pode ser liberado: { $size }
storage-scan = Busca por música nova
storage-scan-every = a cada { $hours } h
storage-scan-manual = ao iniciar e manualmente
storage-clean-button = Limpar
storage-clean-title = Limpar o disco?
storage-clean-hint = Arquivos temporários e restos de trabalhos interrompidos são removidos. A música da biblioteca permanece.
storage-clean-done = Liberado: { $size }

server-settings-title = Configurações do servidor
server-settings-hint = Estas configurações valem para todos.
server-translate-hint = Desligada: nenhuma letra é traduzida.
server-group-defaults = Para quem não escolheu
server-as-interface = Como a interface
server-interface-language-hint = Para quem usa o Telegram em um idioma que o Ownify não tem.
server-group-limits = Limites por pessoa
limit-requests-hint = Uma playlist ou importação conta como um.
limit-tokens-hint = Uma música usa cerca de 2000. Depois disso, as letras ficam sem tradução.
limit-as-server = Como todos: { $value }

settings-group-administration = Administração
people-title = Pessoas
people-hint = Quem pode usar o bot e o Mini App
people-you-chip = você
people-admin = Administrador
people-named = Definido na configuração do servidor
people-use-today = Hoje: pedidos { $requests }, tokens de tradução { $tokens }
people-limits-button = Limites
people-limits-title = Limites: { $name }
people-joined = Por convite, { $date }
people-unnamed = Usuário { $id }
people-remove-button = Remover
people-remove-title = Remover o acesso de { $name }?
people-remove-hint = O bot e o Mini App param de responder em até um minuto. A música e o histórico ficam.
people-removed = Acesso removido: { $name }
invitations-open = Convites em aberto
invitation-until = Até { $date }
invitation-made = Criado em { $date }
invitation-made-by = De { $name }, { $date }
invitation-new-button = Novo convite
invitation-title = Convite
invitation-hint = Uma pessoa pode usar este link até { $date }. Ele não será mostrado de novo.
invitation-revoked-toast = O link não funciona mais
link-copy-button = Copiar link
link-copied = Link copiado
link-no-bot = O endereço do bot ainda não é conhecido: inicie o bot e abra esta página de novo.

settings-lines = Linhas
lines-translated = Só tradução
lines-bilingual = Original + tradução
settings-romanized = Romanizar CJK
settings-romanized-hint = Adiciona a leitura em letras latinas às linhas em chinês, japonês e coreano
settings-group-about = Sobre
about-version = Versão
about-modules = Módulos

about-no-modules = nenhum
about-changes = Novidades
about-changes-button = Lista de mudanças

## Configuration check

checks-again-button = Verificar de novo
checks-just-now = Verificado agora mesmo
server-budget-hint = Para o servidor inteiro. Quando acaba, nada é traduzido até o dia seguinte.

## Import of own files

import-title = Importação
import-hint = Seus arquivos de uma pasta do servidor
import-intro = O Ownify lê as tags e os nomes dos arquivos, organiza tudo na biblioteca e adiciona letras e capas. A pasta no servidor:
import-open-files-button = Abrir arquivos
import-originals = Arquivos originais
import-originals-keep = Manter
import-originals-move = Mover
import-originals-keep-hint = Continuam na pasta. Junto com a biblioteca, podem ocupar o dobro do espaço.
import-originals-move-hint = Saem da pasta assim que entram na biblioteca. Melhor para um acervo grande.
import-translate = Traduzir as letras
import-translate-hint = Gasta solicitações ao modelo de linguagem. Você também pode traduzir um álbum depois.
import-start-button = Importar
import-check-button = Verificar antes
import-stop-button = Parar
import-checking = Examinando os arquivos
import-running = Importando
import-cancelled = A importação foi interrompida. O que já está na biblioteca continua lá.
import-disk-full = A importação parou: o disco está quase cheio.
import-failed = A importação parou por causa de um erro.
import-nothing-new = Nada de novo na pasta.
import-result-check = Só uma verificação: nada foi alterado
import-result-done = A última importação
import-stat-new = Novos
import-stat-present = Já na biblioteca
import-stat-left = Deixados de fora
import-settling = Arquivos ainda sendo copiados: { $count }. Importe de novo daqui a pouco.
import-recognition-failed = O serviço que reconhece músicas pelo som não respondeu. Alguns arquivos podem ter ficado sem nome.
import-left-title = Deixados de fora
import-albums-title = Álbuns e faixas
import-reason-conflict = A biblioteca já tem outro arquivo desta faixa. Escolha o que fazer e importe de novo.
import-reason-unknown = Nem as tags nem o nome dizem que música é esta.
import-reason-unreadable = O arquivo está danificado ou não é música.
import-reason-not-replaced = Não foi possível substituir o arquivo da biblioteca.
import-reason-failed = Não foi possível importar o arquivo.
import-decide-skip = Pular
import-decide-replace = Substituir
import-decide-both = Manter os dois

## Trimming a track, and the page of long silence

trim-title = Cortar
trim-hint = Fique só com uma parte da faixa, por exemplo sem um final longo.
trim-silence-button = Cortar o silêncio
trim-choose-button = Escolher uma parte
trim-start = Início
trim-end = Fim
trim-keep = Fica: { $start } – { $end } · { $length }
trim-listen-button = Ouvir
trim-listen-end-button = Ouvir o fim
trim-stop-button = Parar
trim-question = Cortar a faixa?
trim-question-hint = Será cortado para sempre: { $length }. A letra acompanha a música.
trim-done = Pronto. Agora a faixa dura { $length }
silence-page-title = Silêncio longo
silence-page-hint = Faixas que começam ou terminam com um silêncio longo. O que for cortado não volta.
silence-none = Nenhum silêncio longo
silence-trim-all-button = Cortar todas
silence-all-question = Cortar todas estas faixas?
silence-all-hint = O silêncio longo delas será cortado para sempre.
silence-all-done = Faixas cortadas: { $count }
silence-all-failed = Não foi possível cortar: { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = Cante junto
# What there is: times of every word; a copy without the voice
sing-chip-words = Palavra por palavra
sing-chip-instrumental = Sem voz
sing-open-button = Abrir o karaokê
sing-remove-words-button = Excluir os tempos…
sing-remove-instrumental-button = Excluir o instrumental…
sing-remove-words-question = Excluir os tempos das palavras?
sing-remove-instrumental-question = Excluir a versão sem voz?
sing-remove-hint = A faixa e a letra continuam. O que for excluído pode ser refeito.
sing-removed = Excluído
# Instead of the text on the page of singing
sing-no-times = Ainda não se sabe quando cada linha é cantada.
# Labels for screen readers
sing-play = Tocar
sing-pause = Pausar
sing-position = Posição na faixa
# With or without the voice of the singer
sing-version = Voz do cantor
sing-without-voice = Sem voz
sing-with-voice = Com voz

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = Este dispositivo
# What a device is; also its name when nothing else is known
device-kind-browser = Navegador
device-kind-program = Programa
device-kind-android = Aplicativo Android
# In a browser: a new device is added only from Telegram
device-add-in-telegram = Para adicionar um dispositivo, envie /devices ao bot do Ownify no Telegram.
# $name: "Firefox on Linux"
device-added = Dispositivo conectado: { $name }
# $time: "9:41"
device-code-left = Válido por mais { $time }
device-code-expired = Este código expirou.
device-code-new-button = Novo código
device-code-copy-button = Copiar código
device-code-copied = Código copiado
sign-in-title = Entrar no Ownify
# Where the code comes from
sign-in-hint = Envie /devices ao bot do Ownify no Telegram e escolha “Adicionar dispositivo”: ele mostra um código.
# Above the field for the code
sign-in-code = Código
# Above the field for the name
sign-in-device = Nome deste dispositivo
# "Firefox on Linux"
sign-in-device-name = { $browser } no { $system }
sign-in-button = Entrar
