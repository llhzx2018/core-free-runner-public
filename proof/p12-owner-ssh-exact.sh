sudo bash -c "$(cat <<'P12_SSH'
set -Eeuo pipefail
umask 077
shopt -s nullglob
matches=()
for d in /home/*/htdocs/doc.lanlihong.com; do
  [[ -d "$d" && ! -L "$d" && -f "$d/VERSION" && -f "$d/.env" && \
     -f "$d/public/index.php" && -f "$d/storage/app/private/installed.json" && \
     -f "$d/storage/app/private/vfdoc-update-authorization.json" ]] && matches+=("$d")
done
((${#matches[@]}==1)) || { echo "安全停止：未找到唯一的 doc.lanlihong.com 已安装站点。"; exit 1; }
site="${matches[0]}"
[[ "$(realpath "$site")" == "$site" ]] || { echo "安全停止：站点目录经过了符号链接。"; exit 1; }
version="$(tr -d '[:space:]' < "$site/VERSION")"
if [[ "$version" == 0.1.2 ]]; then echo "P12 已是 v0.1.2，无须升级。"; exit 0; fi
[[ "$version" == 0.1.0 || "$version" == 0.1.1 ]] || { echo "安全停止：不是受支持的已安装版本。"; exit 1; }
uid="$(stat -c %u "$site/.env")"
[[ "$uid" =~ ^[0-9]+$ && "$uid" -ne 0 ]] || { echo "安全停止：站点文件所有者不符合 CloudPanel 安全要求。"; exit 1; }
for f in "$site/storage/app/private/installed.json" "$site/storage/app/private/vfdoc-update-authorization.json"; do
  [[ ! -L "$f" && "$(stat -c %u "$f")" == "$uid" ]] || { echo "安全停止：安装或授权文件归属不匹配。"; exit 1; }
done
record="$(getent passwd "$uid")"
[[ -n "$record" ]] || { echo "安全停止：站点所属 Linux 用户不存在。"; exit 1; }
IFS=: read -r owner _ _ _ _ home _ <<< "$record"
php_bin=""
for bin in php8.4 php8.5 php; do
  command -v "$bin" >/dev/null 2>&1 || continue
  candidate="$(command -v "$bin")"
  if "$candidate" -r 'exit(PHP_VERSION_ID >= 80401 && PHP_VERSION_ID < 80600 && extension_loaded("curl") && extension_loaded("zip") && extension_loaded("mbstring") && extension_loaded("pdo") ? 0 : 1);' >/dev/null 2>&1; then
    php_bin="$candidate"
    break
  fi
done
[[ -n "$php_bin" ]] || { echo "安全停止：没有符合已发行软件要求的 PHP 8.4/8.5 CLI 或必要扩展。"; exit 1; }
echo "站点：$site"
echo "运行用户：$owner"
echo "PHP：$("$php_bin" -r 'echo PHP_VERSION;')"
echo "现有版本：$version"
tmp="$(runuser -u "$owner" -- env -i HOME="$home" PATH=/usr/local/bin:/usr/bin:/bin \
  "$php_bin" -r '
  ini_set("display_errors","0");
  ini_set("log_errors","0");
  $root=$argv[1]??"";
  function stop_p12(string $msg): never { fwrite(STDERR,"安全停止：".$msg."\n"); exit(1); }
  if (!is_dir($root) || !chdir($root)) stop_p12("非法站点目录");
  if (!is_file($root."/vendor/autoload.php") || !is_file($root."/bootstrap/app.php")) stop_p12("非正式 VF Doc 安装");
  require $root."/vendor/autoload.php";
  $app=require $root."/bootstrap/app.php";
  $app->make(\Illuminate\Contracts\Console\Kernel::class)->bootstrap();
  if (base_path()!==$root || parse_url((string)config("app.url"), PHP_URL_HOST)!=="doc.lanlihong.com")
    stop_p12("项目路径或配置域名不匹配");
  $token=$app->make(\App\Update\UpdateCredentialStore::class)->read();
  if (!is_string($token) || $token==="") stop_p12("现有只读更新授权不存在");
  $url="https://api.github.com/repos/llhzx2018/vf-doc/contents/scripts/p12-issued-upgrade-bridge.php?ref=0badf4159a5ab216966d3360c607b66de4d5e28e";
  $ch=curl_init($url);
  if ($ch===false) stop_p12("无法连接官方私有仓");
  curl_setopt_array($ch,[
    CURLOPT_RETURNTRANSFER=>true, CURLOPT_FOLLOWLOCATION=>false,
    CURLOPT_CONNECTTIMEOUT=>10, CURLOPT_TIMEOUT=>40,
    CURLOPT_SSL_VERIFYPEER=>true, CURLOPT_SSL_VERIFYHOST=>2,
    CURLOPT_PROTOCOLS=>CURLPROTO_HTTPS,
    CURLOPT_HTTPHEADER=>[
      "Authorization: Bearer ".$token,
      "Accept: application/vnd.github+json",
      "X-GitHub-Api-Version: 2022-11-28",
      "User-Agent: VF-Doc-P12-Verified-Owner-Recovery"
    ]
  ]);
  $body=curl_exec($ch);
  $status=(int)curl_getinfo($ch,CURLINFO_HTTP_CODE);
  curl_close($ch);
  unset($token);
  if (!is_string($body) || strlen($body)>131072 || $status!==200) stop_p12("官方恢复文件下载失败，未进行升级");
  $json=json_decode($body,true);
  if (!is_array($json) || ($json["sha"]??"")!=="8fbd612e37a87647fc5383872ae12c0c9b289f18" ||
      ($json["encoding"]??"")!=="base64" || !is_string($json["content"]??null))
    stop_p12("官方恢复文件身份校验未通过");
  $code=base64_decode($json["content"],true);
  $expected="4a80509d4b445f3c051934ac4439220c846501bbb0a85d7a39980c68f4c92a2c";
  if (!is_string($code) || strlen($code)!==10350 || !hash_equals($expected,hash("sha256",$code)))
    stop_p12("恢复程序 SHA256 不一致");
  $dir=$root."/storage/app/private";
  if (is_link($dir) || !is_dir($dir) || fileowner($dir)!==posix_geteuid())
    stop_p12("私有临时目录权限不合格");
  $tmp=tempnam($dir,".p12-once-");
  if ($tmp===false) stop_p12("无法创建安全临时文件");
  if (!chmod($tmp,0600) || file_put_contents($tmp,$code)!==strlen($code) ||
      !hash_equals($expected,hash_file("sha256",$tmp))) {
    @unlink($tmp);
    stop_p12("无法安全保存已校验的恢复程序");
  }
  echo $tmp;
' -- "$site")" || { echo "安全停止：未取得已验证的恢复程序。"; exit 1; }
[[ "$tmp" == "$site/storage/app/private/.p12-once-"* && -f "$tmp" && ! -L "$tmp" ]] || { echo "安全停止：临时文件路径异常。"; exit 1; }
trap 'if [[ -n "${tmp:-}" && "$tmp" == "$site/storage/app/private/.p12-once-"* ]]; then rm -f -- "$tmp"; fi' EXIT
echo "恢复程序 SHA256 已核对。"
for step in 1 2; do
  current="$(tr -d '[:space:]' < "$site/VERSION")"
  [[ "$current" == 0.1.2 ]] && break
  case "$current" in
    0.1.0) expected=0.1.1 ;;
    0.1.1) expected=0.1.2 ;;
    *) echo "安全停止：站点版本异常。"; exit 1 ;;
  esac
  echo "将执行 $current → $expected；按提示输入管理员密码，再输入 YES 确认。"
  runuser -u "$owner" -- env -i HOME="$home" PATH=/usr/local/bin:/usr/bin:/bin \
    "$php_bin" "$tmp" "$site" || { echo "升级未确认完成，停止后续步骤并保留原有恢复状态。"; exit 1; }
  [[ "$(tr -d '[:space:]' < "$site/VERSION")" == "$expected" ]] || { echo "安全停止：升级后版本反验失败。"; exit 1; }
  echo "v$expected 已完成。"
done
[[ "$(tr -d '[:space:]' < "$site/VERSION")" == 0.1.2 ]] || { echo "安全停止：最终版本未确认。"; exit 1; }
echo "P12 v0.1.2 版本确认成功；程序临时文件自动清理。"
P12_SSH
)"