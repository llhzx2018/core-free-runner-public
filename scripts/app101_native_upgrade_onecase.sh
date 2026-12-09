#!/usr/bin/env bash
set -Eeuo pipefail
set +x
umask 077
tmp="$RUNNER_TEMP/app101-native-$GITHUB_RUN_ID"
src="$GITHUB_WORKSPACE/harness/wordpress-phase3/docker-compose.yml"
export APP101_TEST_ROOT="$tmp"
export COMPOSE_PROJECT_NAME="app101native_$GITHUB_RUN_ID"
export VF_HTTP_PORT="$((19500 + GITHUB_RUN_ID % 12000))"
export VF_DB_PORT="$((34000 + GITHUB_RUN_ID % 12000))"
cleanup() {
  docker compose -f "$src" -f "$tmp/db-ports.yml" down -v --remove-orphans >/dev/null 2>&1 || true
  rm -rf -- "$tmp"
  test ! -e "$tmp"
  echo APP101_NATIVE_PRIVATE_WORKSPACE_CLEANUP=PASS
}
trap cleanup EXIT
unset GH_TOKEN VF_PRIVATE_READ_TOKEN
mkdir -p "$tmp/hostwp" "$tmp/stage" "$tmp/recovery" "$tmp/extract"
python3 - "$tmp" <<'PY'
from pathlib import Path
import sys,zipfile,re
p=Path(sys.argv[1])
with zipfile.ZipFile(p/'candidate.zip') as src,zipfile.ZipFile(p/'future-fixture.zip','x') as out:
    for item in src.infolist():
        data=src.read(item)
        if item.filename=='vf-tools-theme/style.css':
            data,n=re.subn(rb'^Version: 1\.35\.230$',b'Version: 1.35.231',data,count=1,flags=re.M)
            assert n==1
        elif item.filename=='vf-tools-theme/inc/runtime-constants.php':
            data=data.replace(b"define('VF_THEME_VERSION', '1.35.230')",b"define('VF_THEME_VERSION', '1.35.231')")
        out.writestr(item,data)
with zipfile.ZipFile(p/'old.zip') as z:
    assert z.testzip() is None
    assert all(n.startswith('vf-tools-theme/') and '..' not in Path(n).parts and '\\' not in n for n in z.namelist())
    z.extractall(p/'extract')
PY
printf 'services:\n  db:\n    ports:\n      - "127.0.0.1:%s:3306"\n' "$VF_DB_PORT" > "$tmp/db-ports.yml"
docker compose -f "$src" -f "$tmp/db-ports.yml" pull db wordpress >/dev/null
docker compose -f "$src" -f "$tmp/db-ports.yml" up -d db wordpress >/dev/null
cid="$(docker compose -f "$src" -f "$tmp/db-ports.yml" ps -q wordpress)"
test -n "$cid"
ready=0
for i in $(seq 1 60); do
  if curl -fsS --max-time 5 "http://127.0.0.1:$VF_HTTP_PORT/wp-admin/install.php" -o /dev/null 2>/dev/null; then ready=1; break; fi
  sleep 2
done
test "$ready" = 1
curl -fsS --max-time 30 -X POST \
 --data-urlencode 'weblog_title=Isolated APP101' \
 --data-urlencode 'user_name=app101_fixture_admin' \
 --data-urlencode 'admin_password=Isolated-WP-fixture-only-2026!' \
 --data-urlencode 'admin_password2=Isolated-WP-fixture-only-2026!' \
 --data-urlencode 'pw_weak=on' --data-urlencode 'admin_email=fixture@example.invalid' \
 --data-urlencode 'blog_public=0' --data-urlencode 'Submit=Install WordPress' \
 "http://127.0.0.1:$VF_HTTP_PORT/wp-admin/install.php?step=2" -o "$tmp/install.html"
docker cp "$cid:/var/www/html/." "$tmp/hostwp/"
cp -a "$tmp/extract/vf-tools-theme" "$tmp/hostwp/wp-content/themes/"
export WORDPRESS_DB_HOST="127.0.0.1:$VF_DB_PORT"
export WORDPRESS_DB_USER=vf_runner WORDPRESS_DB_PASSWORD=vf_runner_ephemeral WORDPRESS_DB_NAME=vf_test
export WORDPRESS_CONFIG_EXTRA="define('WP_ENVIRONMENT_TYPE','development'); define('DISALLOW_FILE_EDIT',true);"
for mode in baseline legacy deny fault permanent restore verify; do
  if ! php "$GITHUB_WORKSPACE/scripts/app101_native_upgrade_onecase.php" "$mode" > "$tmp/wp.log" 2>&1; then
    grep -E '^APP101_WP_NATIVE=FAIL;PHASE=[A-Z_]+;CODE=[A-Z0-9_]+;LINE=[0-9]+$' "$tmp/wp.log" || echo APP101_WP_NATIVE=FAIL_UNCLASSIFIED
    exit 1
  fi
  grep -E '^APP101_[A-Z_]+=PASS$' "$tmp/wp.log"
done
echo APP101_NATIVE_WORDPRESS_ACCEPTANCE=PASS
