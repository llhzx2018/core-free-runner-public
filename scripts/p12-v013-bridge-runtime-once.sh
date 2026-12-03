#!/usr/bin/env bash
set -Eeuo pipefail
set +x
umask 077

test "${GITHUB_REPOSITORY:-}" = 'llhzx2018/core-free-runner-public'
test "${GITHUB_ACTOR:-}" = 'llhzx2018'
test "${GITHUB_TRIGGERING_ACTOR:-}" = 'llhzx2018'
test -n "${VF_READ_TOKEN:-}" || { echo P12_PUBLIC_READ_CAPABILITY=MISSING; exit 78; }
for cmd in php curl unzip script git; do command -v "$cmd" >/dev/null; done
php -r 'exit(PHP_VERSION_ID>=80401 && PHP_VERSION_ID<80600 && extension_loaded("curl") && extension_loaded("zip") && extension_loaded("mbstring") && extension_loaded("pdo_sqlite") ? 0 : 1);'

work="$RUNNER_TEMP/p12-v013-bridge-$GITHUB_RUN_ID"
test ! -e "$work"
install -d -m 0700 "$work" "$work/site" "$work/source/scripts"
cleanup() {
  rc=$?
  set +e
  rm -rf -- "$work"
  test ! -e "$work" || exit 2
  echo P12_V013_PUBLIC_BRIDGE_CLEANUP=PASS
  exit "$rc"
}
trap cleanup EXIT

api_get() {
  local label="$1" accept="$2" url="$3" dest="$4" rc=0
  echo "P12_V013_READ_${label}=START"
  for attempt in 1 2; do
    set +e
    curl --http1.1 --fail --location --silent --show-error --proto '=https' --proto-redir '=https' \
      --connect-timeout 30 --max-time 180 \
      -H "Authorization: Bearer $VF_READ_TOKEN" \
      -H "Accept: $accept" -H 'X-GitHub-Api-Version: 2022-11-28' \
      "$url" -o "$dest"
    rc=$?
    set -e
    if test "$rc" = 0; then break; fi
    case "$rc" in
      6|18|28|35|52|55|56|92) test "$attempt" = 1 || exit "$rc"; sleep 90 ;;
      *) echo "P12_V013_READ_${label}=DENIED_OR_FAILED"; exit "$rc" ;;
    esac
  done
  test "$rc" = 0
  echo "P12_V013_READ_${label}=PASS"
}

api_get CHANNEL 'application/vnd.github.raw+json' \
  'https://api.github.com/repos/llhzx2018/core-updates/contents/projects/VF-DOC.json?ref=main' "$work/channel.json"
test "$(git hash-object "$work/channel.json")" = '5f6420d0b7ece6b42586e06a5292d939a3292b94'
python3 -I -B - "$work/channel.json" <<'PY'
import json,sys
c=json.load(open(sys.argv[1]))
assert c['schema']=='vf-doc.update/1'
assert c['channel']=='VF-DOC' and c['repository']=='llhzx2018/vf-doc'
assert c['version']=='0.1.2' and c['supported_from']==['0.1.1']
assert set(c['upgrade_routes'])=={'0.1.0','0.1.1'}
print('P12_V013_PUBLIC_CURRENT_CHANNEL_V012=PASS')
PY

api_get ORIGINAL_FULL 'application/octet-stream' \
  'https://api.github.com/repos/llhzx2018/vf-doc/releases/assets/825383594' "$work/v010-full.zip"
test "$(stat -c %s "$work/v010-full.zip")" = 8269958
test "$(sha256sum "$work/v010-full.zip" | cut -d' ' -f1)" = f8b55d67cb9c13c44aadea85ce29afbc6f42c3a7218ad6f9f02310b9bc1d2023

api_get CURRENT_HELPER 'application/vnd.github.raw+json' \
  'https://api.github.com/repos/llhzx2018/vf-doc/contents/scripts/p12-issued-upgrade-bridge.php?ref=fb7c50d5c0deb19c71976294bb85e0e6385456df' "$work/source/scripts/p12-issued-upgrade-bridge.php"
test "$(stat -c %s "$work/source/scripts/p12-issued-upgrade-bridge.php")" = 16129
test "$(git hash-object "$work/source/scripts/p12-issued-upgrade-bridge.php")" = 9ba1eba24efdc06f62b9337fec07c7509437efc0
test "$(sha256sum "$work/source/scripts/p12-issued-upgrade-bridge.php" | cut -d' ' -f1)" = 9b09dbec9db1c3153d44e26be9614fcbc0f026ca139d3e71b5b93d71ef751d21
php -l "$work/source/scripts/p12-issued-upgrade-bridge.php" >/dev/null
echo P12_V013_CURRENT_HELPER_EXACT_IDENTITY=PASS

unzip -q "$work/v010-full.zip" -d "$work/site"
test "$(cat "$work/site/VERSION")" = 0.1.0

cat >"$work/install.php" <<'PHP'
<?php
declare(strict_types=1);
$root=$argv[1]; $receipt=$argv[2]; $token=getenv('VF_READ_TOKEN');
if (!is_string($token) || $token==='') throw new RuntimeException('token missing');
chdir($root); require $root.'/vendor/autoload.php';
$service=new \App\Install\FreshInstallService($root,new \App\Install\EnvironmentCheck(),new \App\Update\ReadOnlyTokenVerifier());
$result=$service->install([
  'site_name'=>'P12 bridge runtime','admin_username'=>'admin','admin_email'=>'bridge@example.com',
  'admin_password'=>'P12Bridge!2026','admin_password_confirm'=>'P12Bridge!2026',
  'database_engine'=>'sqlite','github_read_token'=>'',
], 'https://bridge-runtime.invalid');
if (($result['status']??null)!=='INSTALLED') throw new RuntimeException('install failed');
$app=require $root.'/bootstrap/app.php';
$app->make(\Illuminate\Contracts\Console\Kernel::class)->bootstrap();
$app->make(\App\Update\UpdateCredentialStore::class)->save($token);
$user=\Illuminate\Support\Facades\DB::table('users')->first();
if (!$user) throw new RuntimeException('admin missing');
\Illuminate\Support\Facades\DB::table('materials')->insert([
  'owner_id'=>$user->id,'title'=>'P12 bridge sentinel','body'=>'preserve-me','state'=>'scratch',
  'created_at'=>now(),'updated_at'=>now(),
]);
$private=storage_path('app/private');
file_put_contents($private.'/bridge-sentinel.bin',"P12-BRIDGE-SENTINEL\n"); chmod($private.'/bridge-sentinel.bin',0600);
file_put_contents($receipt,json_encode([
  'password'=>(string)$user->password,'attachment'=>hash_file('sha256',$private.'/bridge-sentinel.bin')
],JSON_THROW_ON_ERROR));
echo "P12_BRIDGE_DISPOSABLE_V010_INSTALL=PASS\n";
PHP
VF_READ_TOKEN="$VF_READ_TOKEN" php "$work/install.php" "$work/site" "$work/before.json"

cat >"$work/verify.php" <<'PHP'
<?php
declare(strict_types=1);
$root=$argv[1]; $expected=$argv[2]; $before=json_decode(file_get_contents($argv[3]),true,8,JSON_THROW_ON_ERROR);
$token=getenv('VF_READ_TOKEN');
chdir($root); require $root.'/vendor/autoload.php'; $app=require $root.'/bootstrap/app.php';
$app->make(\Illuminate\Contracts\Console\Kernel::class)->bootstrap();
if (trim(file_get_contents($root.'/VERSION'))!==$expected) throw new RuntimeException('version mismatch');
$user=\Illuminate\Support\Facades\DB::table('users')->first();
if (!$user || !hash_equals($before['password'],(string)$user->password)) throw new RuntimeException('admin changed');
$body=\Illuminate\Support\Facades\DB::table('materials')->where('title','P12 bridge sentinel')->value('body');
if ($body!=='preserve-me') throw new RuntimeException('data changed');
$path=storage_path('app/private/bridge-sentinel.bin');
if (!is_file($path) || !hash_equals($before['attachment'],hash_file('sha256',$path))) throw new RuntimeException('private file changed');
$stored=$app->make(\App\Update\UpdateCredentialStore::class)->read();
if (!is_string($stored) || !is_string($token) || !hash_equals($stored,$token)) throw new RuntimeException('authorization changed');
if (is_file(storage_path('app/private/.vfdoc-control/atomic-active.json'))) throw new RuntimeException('active journal remains');
echo "P12_BRIDGE_STATE_PRESERVED_{$expected}=PASS\n";
PHP

run_hop() {
  local from="$1" to="$2" rc=0\n  local log="$work/hop-$from-$to.log"
  set +e
  printf '%s\n%s\n' 'P12Bridge!2026' 'YES' | \
    env -i HOME="$HOME" PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 \
    script -qfec "php '$work/source/scripts/p12-issued-upgrade-bridge.php' '$work/site'" "$log"
  rc=$?
  echo "P12_V013_HELPER_PTY_RC=$rc"
  set -e
  if test "$rc" -ne 0; then
    grep -aoE 'REFUSED_OR_FAILED stage=[a-z0-9-]+' "$log" | tail -n 1 || echo P12_V013_HELPER_STAGE=UNKNOWN
    exit "$rc"
  fi
  if ! grep -aF "ATOMIC_COMMITTED $from -> $to" "$log" >/dev/null; then
    grep -aoE 'REFUSED_OR_FAILED stage=[a-z0-9-]+|CANCELLED' "$log" | tail -n 2 || true
    echo P12_V013_HELPER_TERMINAL_MARKER_MISSING
    exit 1
  fi
  VF_READ_TOKEN="$VF_READ_TOKEN" php "$work/verify.php" "$work/site" "$to" "$work/before.json"
}

run_hop 0.1.0 0.1.1
run_hop 0.1.1 0.1.2
test "$(cat "$work/site/VERSION")" = 0.1.2
backups="$(find "$work/site/storage/app/private/.vfdoc-control" -type f -name 'before-backup.zip' 2>/dev/null | wc -l)"
test "$backups" -ge 2
while IFS= read -r z; do unzip -tqq "$z"; done < <(find "$work/site/storage/app/private/.vfdoc-control" -type f -name 'before-backup.zip')
echo P12_V013_NEW_HELPER_REAL_TTY_PASSWORD_OFFICIAL_ATOMIC=PASS
echo P12_V013_NEW_HELPER_TWO_HOP_V010_TO_V012=PASS
echo P12_V013_NEW_HELPER_BACKUP_DATA_ADMIN_TOKEN_PRIVATE_FILE=PASS
