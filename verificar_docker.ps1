# Verificacao ponta a ponta do ambiente Docker (Windows PowerShell 5.1+).
#
# Uso:   .\verificar_docker.ps1            (sobe tudo e testa)
#        .\verificar_docker.ps1 -Limpar    (apaga volume do banco antes: teste do zero)
#
# O que e verificado:
#   1. Docker ativo e docker-compose.yml valido
#   2. Containers sobem e ficam healthy; tabelas existem no PostgreSQL
#   3. Controlador envia status_dispositivo e termina com codigo 0
#   4. Status gravados, ocorrencias Critical geradas e notificadas
#   5. Admin nunca recebe e-mail; admin ve quais e-mails foram / nao foram enviados
#   6. Operador ve apenas os proprios e-mails e nao acessa auditoria
#   7. Admin cria/atualiza dispositivos; operador nao
#   8. Falha da api_notificacao: status e salvo e e-mails ficam registrados como NAO enviados

param([switch]$Limpar)

# "Continue": docker escreve progresso no stderr, o que no PS 5.1 com "Stop" viraria erro.
# Falhas reais sao tratadas por $LASTEXITCODE / throw.
$ErrorActionPreference = "Continue"
Set-Location -Path $PSScriptRoot

$script:Falhas = 0
$script:Sucessos = 0

function Ok($msg)    { $script:Sucessos++; Write-Host "  [OK]   $msg" -ForegroundColor Green }
function Falha($msg) { $script:Falhas++;   Write-Host "  [FALHA] $msg" -ForegroundColor Red }
function Info($msg)  { Write-Host "         $msg" -ForegroundColor DarkGray }
function Etapa($msg) { Write-Host ""; Write-Host "== $msg" -ForegroundColor Cyan }
function Checar($condicao, $msg) { if ($condicao) { Ok $msg } else { Falha $msg } }

function Compose {
    & docker compose @args
    if ($LASTEXITCODE -ne 0) { throw "Falha: docker compose $($args -join ' ')" }
}

# ---------------------------------------------------------------- .env
if (-not (Test-Path ".env")) { throw "Arquivo .env nao encontrado. Copie .env-example para .env e preencha." }
$envVars = @{}
Get-Content ".env" | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$') { $envVars[$Matches[1]] = $Matches[2].Trim('"', "'") }
}
$API_KEY = $envVars["API_KEY"]
$DB_USER = if ($envVars["DB_USER"]) { $envVars["DB_USER"] } else { "hu_user" }
$DB_NAME = if ($envVars["DB_NAME"]) { $envVars["DB_NAME"] } else { "monitoramento" }
if (-not $API_KEY) { throw "API_KEY vazio no .env" }

$GESTAO = "http://127.0.0.1:5000"
$NOTIF  = "http://127.0.0.1:5001"
$ADMIN_EMAIL = "admin@HU.com.br"
$ADMIN_SENHA = "1234"

# ---------------------------------------------------------------- helpers HTTP / SQL
function Basic($usuario, $senha) {
    "Basic " + [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("${usuario}:${senha}"))
}

function Api {
    param(
        [string]$Metodo, [string]$Url, $Corpo = $null,
        [string]$Usuario = $null, [string]$Senha = $null, [switch]$SemApiKey
    )
    $headers = @{}
    if (-not $SemApiKey) { $headers["X-API-Key"] = $API_KEY }
    if ($Usuario) { $headers["Authorization"] = Basic $Usuario $Senha }
    $params = @{ Method = $Metodo; Uri = $Url; Headers = $headers; UseBasicParsing = $true; TimeoutSec = 30; ErrorAction = "Stop" }
    if ($null -ne $Corpo) {
        $params["Body"] = [Text.Encoding]::UTF8.GetBytes(($Corpo | ConvertTo-Json -Depth 5))
        $params["ContentType"] = "application/json; charset=utf-8"
    }
    try {
        $resp = Invoke-WebRequest @params
        $status = [int]$resp.StatusCode
        $bruto = [Text.Encoding]::UTF8.GetString($resp.RawContentStream.ToArray())
    } catch [System.Net.WebException] {
        if (-not $_.Exception.Response) { throw }
        $status = [int]$_.Exception.Response.StatusCode
        $leitor = New-Object IO.StreamReader($_.Exception.Response.GetResponseStream(), [Text.Encoding]::UTF8)
        $bruto = $leitor.ReadToEnd()
    }
    $dados = $null
    if ($bruto -and $bruto.Trim()) { try { $dados = $bruto | ConvertFrom-Json } catch { $dados = $bruto } }
    [pscustomobject]@{ Status = $status; Dados = $dados }
}

function Sql($consulta) {
    $saida = & docker compose exec -T db psql -U $DB_USER -d $DB_NAME -tA -c $consulta
    if ($LASTEXITCODE -ne 0) { throw "Falha no psql: $consulta" }
    ($saida | Out-String).Trim()
}

# ================================================================= 1. Docker
Etapa "1. Docker e docker-compose.yml"
& docker info --format "{{.ServerVersion}}" *> $null
if ($LASTEXITCODE -ne 0) { throw "Docker nao esta rodando. Inicie o Docker Desktop e rode novamente." }
Ok "Docker ativo"

# Docker Desktop guarda imagens/containers num disco virtual no C:. Com o C: cheio,
# esse disco vira somente-leitura e todo build falha com "read-only file system".
$livreGB = [math]::Round((Get-PSDrive C).Free / 1GB, 1)
if ($livreGB -lt 5) {
    throw "Apenas $livreGB GB livres no C:. Libere espaco (minimo ~5 GB), reinicie o Docker Desktop e rode novamente."
}
Ok "Espaco livre no C: ($livreGB GB)"
& docker system df *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Docker nao consegue gravar no proprio disco (read-only?). Reinicie o Docker Desktop (ou 'wsl --shutdown') e rode novamente."
}
& docker compose config -q
Checar ($LASTEXITCODE -eq 0) "docker-compose.yml valido"

if ($Limpar) {
    Info "Removendo containers e volume do banco (-Limpar)..."
    Compose down -v --remove-orphans
}

# ================================================================= 2. Containers
Etapa "2. Build e subida dos containers (db, api_gestao, api_notificacao)"
Compose up -d --build --wait db api_gestao api_notificacao

foreach ($c in @("hu_postgres", "hu_api_gestao", "hu_api_notificacao")) {
    $estado = (& docker inspect --format "{{.State.Status}}/{{if .State.Health}}{{.State.Health.Status}}{{end}}" $c).Trim()
    Checar ($estado -eq "running/healthy") "$c -> $estado"
}

$tabelas = Sql "SELECT string_agg(lower(table_name), ',' ORDER BY table_name) FROM information_schema.tables WHERE table_schema='public'"
foreach ($t in @("usuario", "dispositivo", "status_dispositivos", "alarme", "ocorrencia_alarme", "notificacao_alarme")) {
    Checar (($tabelas -split ',') -contains $t) "Tabela $t existe"
}
Checar ([int](Sql "SELECT COUNT(*) FROM Alarme") -ge 4) "Alarmes base cadastrados"
Checar ([int](Sql "SELECT COUNT(*) FROM Usuario WHERE perfil='admin'") -ge 1) "Usuario admin cadastrado"

# ================================================================= 3. Controlador
Etapa "3. Controlador envia status_dispositivo"
Compose build controlador
& docker compose run --rm controlador
Checar ($LASTEXITCODE -eq 0) "Controlador terminou com codigo 0"

# ================================================================= 4. Gravacao e alarmes
Etapa "4. Status gravados, alarmes criticos e notificacoes"
$nStatus = [int](Sql "SELECT COUNT(*) FROM status_dispositivos")
Checar ($nStatus -ge 100) "status_dispositivos gravados no PostgreSQL ($nStatus)"

$r = Api GET "$GESTAO/" -SemApiKey
Checar ($r.Status -eq 401) "api_gestao recusa requisicao sem X-API-Key ($($r.Status))"
$r = Api POST "$NOTIF/notificar" -Corpo @{ id_ocorrencia = 1 }
Checar ($r.Status -eq 401) "api_notificacao /notificar exige X-Internal-API-Key ($($r.Status))"

$nCrit = [int](Sql "SELECT COUNT(*) FROM Ocorrencia_alarme o JOIN Alarme a ON a.tipo=o.tipo WHERE a.severidade='Critical'")
Checar ($nCrit -gt 0) "Ocorrencias Critical geradas ($nCrit)"

$semNotif = [int](Sql @"
SELECT COUNT(*) FROM Ocorrencia_alarme o JOIN Alarme a ON a.tipo=o.tipo
WHERE a.severidade='Critical'
  AND NOT EXISTS (SELECT 1 FROM Notificacao_alarme n WHERE n.id_ocorrencia=o.id_ocorrencia)
"@)
Checar ($semNotif -eq 0) "Toda ocorrencia Critical tem notificacoes registradas (sem registro: $semNotif)"

$warnNotif = [int](Sql "SELECT COUNT(*) FROM Notificacao_alarme n JOIN Ocorrencia_alarme o ON o.id_ocorrencia=n.id_ocorrencia JOIN Alarme a ON a.tipo=o.tipo WHERE a.severidade<>'Critical'")
Checar ($warnNotif -eq 0) "Alarmes nao-Critical (porta) nao geram e-mail"

$naoAutorizados = [int](Sql "SELECT COUNT(*) FROM Notificacao_alarme n JOIN Usuario u ON u.email=n.email WHERE u.perfil='admin' OR u.pode_receber=FALSE")
Checar ($naoAutorizados -eq 0) "Nenhum e-mail para admin ou usuario sem permissao"

# ================================================================= 5. Admin: auditoria de envio
Etapa "5. Admin ve quais e-mails foram / nao foram enviados"
$r = Api GET "$NOTIF/notificacoes/verificacao" -Usuario $ADMIN_EMAIL -Senha $ADMIN_SENHA
Checar ($r.Status -eq 200) "Admin acessa /notificacoes/verificacao ($($r.Status))"
$v = $r.Dados
$totalBanco = [int](Sql "SELECT COUNT(*) FROM Notificacao_alarme")
Checar ($v.total_notificacoes -eq $totalBanco) "Total do relatorio = total no banco ($totalBanco)"
Checar (($v.emails_entregues + $v.emails_nao_entregues) -eq $v.total_notificacoes) "Entregues ($($v.emails_entregues)) + nao entregues ($($v.emails_nao_entregues)) = total"
Checar (@($v.detalhes_falhas).Count -eq $v.emails_nao_entregues) "Relatorio lista cada e-mail NAO enviado"
Checar (@($v.detalhes_entregues).Count -eq $v.emails_entregues) "Relatorio lista cada e-mail enviado"
if (@($v.detalhes_falhas).Count -gt 0) {
    $f = @($v.detalhes_falhas)[0]
    Checar ($f.email -and $f.nome -and $f.tipo -and ($f.enviou -eq $false)) "Detalhe da falha traz destinatario, nome, ocorrencia e enviou=false"
    Info "Exemplo de falha: ocorrencia #$($f.id_ocorrencia) -> $($f.email) ($($f.tipo))"
}

$r = Api GET "$NOTIF/notificacoes?enviou=false" -Usuario $ADMIN_EMAIL -Senha $ADMIN_SENHA
Checar ($r.Status -eq 200 -and (@($r.Dados) | Where-Object { $_.enviou -ne $false }).Count -eq 0) "Filtro ?enviou=false retorna apenas nao enviados ($(@($r.Dados).Count))"
$r = Api GET "$NOTIF/notificacoes?enviou=true" -Usuario $ADMIN_EMAIL -Senha $ADMIN_SENHA
Checar ($r.Status -eq 200 -and (@($r.Dados) | Where-Object { $_.enviou -ne $true }).Count -eq 0) "Filtro ?enviou=true retorna apenas enviados ($(@($r.Dados).Count))"

$r = Api GET "$GESTAO/notificacoes" -Usuario $ADMIN_EMAIL -Senha $ADMIN_SENHA
Checar ($r.Status -eq 200 -and @($r.Dados).Count -eq $totalBanco) "Admin ve todas as notificacoes na api_gestao ($(@($r.Dados).Count))"

# ================================================================= 6. Operador
Etapa "6. Operador ve apenas os proprios e-mails"
$operador = Sql "SELECT email FROM Usuario WHERE perfil='operador' AND pode_receber=TRUE ORDER BY email LIMIT 1"
$senhaOp = $operador   # popular_banco usa o proprio e-mail como senha
Info "Operador de teste: $operador"

$r = Api GET "$GESTAO/notificacoes" -Usuario $operador -Senha $senhaOp
$outros = @($r.Dados) | Where-Object { $_.email -ne $operador }
$doBanco = [int](Sql "SELECT COUNT(*) FROM Notificacao_alarme WHERE email='$operador'")
Checar ($r.Status -eq 200 -and $outros.Count -eq 0) "Operador nao ve e-mails de outros usuarios"
Checar (@($r.Dados).Count -eq $doBanco) "Operador ve todos os proprios e-mails ($doBanco)"

$r = Api GET "$GESTAO/notificacoes?email=$ADMIN_EMAIL" -Usuario $operador -Senha $senhaOp
Checar ((@($r.Dados) | Where-Object { $_.email -ne $operador }).Count -eq 0) "Operador nao burla o filtro com ?email="

$r = Api GET "$NOTIF/notificacoes/verificacao" -Usuario $operador -Senha $senhaOp
Checar ($r.Status -eq 403) "Operador bloqueado na auditoria de envio ($($r.Status))"

$r = Api GET "$GESTAO/dispositivos" -Usuario $ADMIN_EMAIL -Senha $ADMIN_SENHA
Checar ($r.Status -eq 200 -and @($r.Dados).Count -eq [int](Sql "SELECT COUNT(*) FROM Dispositivo")) "Admin ve todos os dispositivos"

# ================================================================= 7. CRUD de dispositivos
Etapa "7. Admin cria e atualiza dispositivos"
$idTeste = 999
Api DELETE "$GESTAO/dispositivos/$idTeste" -Usuario $ADMIN_EMAIL -Senha $ADMIN_SENHA | Out-Null

$r = Api POST "$GESTAO/dispositivos" -Corpo @{ id_dispositivo = $idTeste; nome_dispositivo = "Teste" } -Usuario $operador -Senha $senhaOp
Checar ($r.Status -eq 403) "Operador NAO cria dispositivo ($($r.Status))"
$r = Api POST "$GESTAO/dispositivos" -Corpo @{ id_dispositivo = $idTeste; nome_dispositivo = "Teste" } -Usuario $ADMIN_EMAIL -Senha $ADMIN_SENHA
Checar ($r.Status -eq 201) "Admin cria dispositivo ($($r.Status))"
$r = Api PUT "$GESTAO/dispositivos/$idTeste" -Corpo @{ nome_dispositivo = "Teste Atualizado" } -Usuario $operador -Senha $senhaOp
Checar ($r.Status -eq 403) "Operador NAO atualiza dispositivo ($($r.Status))"
$r = Api PUT "$GESTAO/dispositivos/$idTeste" -Corpo @{ nome_dispositivo = "Teste Atualizado" } -Usuario $ADMIN_EMAIL -Senha $ADMIN_SENHA
Checar ($r.Status -eq 200) "Admin atualiza dispositivo ($($r.Status))"
$r = Api GET "$GESTAO/dispositivos/$idTeste" -Usuario $ADMIN_EMAIL -Senha $ADMIN_SENHA
Checar ($r.Dados.nome_dispositivo -eq "Teste Atualizado") "Atualizacao persistida no banco"
$r = Api DELETE "$GESTAO/dispositivos/$idTeste" -Usuario $ADMIN_EMAIL -Senha $ADMIN_SENHA
Checar ($r.Status -eq 204) "Dispositivo de teste removido ($($r.Status))"

# ================================================================= 8. Falha da api_notificacao
Etapa "8. api_notificacao fora do ar: falha fica registrada para o admin"
$destinatarios = [int](Sql "SELECT COUNT(*) FROM Usuario WHERE pode_receber=TRUE AND perfil<>'admin'")
$tempo = "2099-12-31 " + (Get-Date -Format "HH:mm:ss.fff")
try {
    Compose stop api_notificacao
    Info "api_notificacao parada; enviando leitura com temperatura critica..."
    $corpo = @{ temperatura = 15.0; umidade = 60.0; status_porta = $false; status_energia = $true; tempo = $tempo; id_dispositivo = 1 }
    $r = Api POST "$GESTAO/status" -Corpo $corpo
    Checar ($r.Status -eq 201) "Status salvo mesmo com api_notificacao fora ($($r.Status))"
    $alarme = @($r.Dados.alarmes_gerados) | Where-Object { $_.severidade -eq "Critical" } | Select-Object -First 1
    Checar ($null -ne $alarme -and $alarme.notificacao_disparada -eq $false) "Resposta indica notificacao_disparada=false"
    if ($alarme) {
        $idOc = $alarme.id_ocorrencia
        $regs = [int](Sql "SELECT COUNT(*) FROM Notificacao_alarme WHERE id_ocorrencia=$idOc AND enviou=FALSE")
        Checar ($regs -eq $destinatarios) "Ocorrencia #${idOc}: $regs/$destinatarios destinatarios registrados como NAO enviados"
    }
} finally {
    Info "Religando api_notificacao..."
    Compose up -d --wait api_notificacao
}
if ($alarme) {
    $r = Api GET "$NOTIF/notificacoes?id_ocorrencia=$idOc&enviou=false" -Usuario $ADMIN_EMAIL -Senha $ADMIN_SENHA
    Checar (@($r.Dados).Count -eq $destinatarios) "Admin enxerga as falhas da ocorrencia #$idOc na auditoria"
}

# ================================================================= Resumo
Write-Host ""
$cor = if ($script:Falhas -eq 0) { "Green" } else { "Red" }
Write-Host "Resultado: $($script:Sucessos) OK, $($script:Falhas) FALHA(S)" -ForegroundColor $cor
Write-Host "Containers continuam rodando. Para parar: docker compose down   (com -v apaga o banco)"
if ($script:Falhas -gt 0) { exit 1 }
