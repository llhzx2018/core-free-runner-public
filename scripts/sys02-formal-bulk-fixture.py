"""Adapt existing accepted private disposable fixture for exact issued bulk apply.
Only the not-yet-live channel response is replayed. All release/asset/identity requests
use real original SDK/WordPress HTTP. Never print the credential or raw logs."""
import sys,pathlib
n,old,src,out=sys.argv[1:]
s=pathlib.Path(src).read_text()
assert n in ('102','103')
def rep(a,b):
    global s
    assert s.count(a)==1, 'fixture anchor mismatch: '+a[:50]
    s=s.replace(a,b,1)
provider='App'+n+'FixtureProvider'
check='check'+n
slug='vf-ops/vf-ops.php' if n=='102' else 'vf-tool-m3u8/vf-tool-m3u8.php'
component='S01-C02' if n=='102' else 'S01-C03'
ns=r'VF\Ops\UpdateSdk' if n=='102' else r'VFToolsM3U8\Consumer_vf_tool_m3u8'
start=s.index('namespace '+ns+' {')
end=s.index('\nnamespace {',start+1)
s=s[:start]+'''namespace NAMESPACE {
    function curl_init($url) {
        $url=(string)$url;
        $match='https://api.github.com/repositories/1334867234/contents/projects/COMPONENT-PERMANENT.json?ref=main';
        if ($url===$match) { return (object)['fixture_manifest'=>true,'opts'=>[]]; }
        if (str_starts_with($url,'https://api.github.com/repositories/')) { \\PROVIDER::$calls[]=$url; }
        return \\curl_init($url);
    }
    function curl_setopt_array($h,$opts) {
        if ($h instanceof \\stdClass && !empty($h->fixture_manifest)) { $h->opts=$opts; return true; }
        return \\curl_setopt_array($h,$opts);
    }
    function curl_exec($h) {
        if ($h instanceof \\stdClass && !empty($h->fixture_manifest)) {
            $opts=$h->opts;
            $auth=array_values(array_filter($opts[CURLOPT_HTTPHEADER]??[],static fn($x)=>stripos($x,'Authorization:')===0));
            if ($auth!==['Authorization: Bearer '.getenv('VF_PRIVATE_READ_TOKEN')] ||
                ($opts[CURLOPT_SSL_VERIFYPEER]??null)!==true ||
                ($opts[CURLOPT_SSL_VERIFYHOST]??null)!==2 ||
                ($opts[CURLOPT_FOLLOWLOCATION]??null)!==false) { throw new \\RuntimeException('DRAFT_MANIFEST_BOUNDARY'); }
            \\PROVIDER::$calls[]='DRAFT_MANIFEST';
            $body=file_get_contents(getenv('VF_PROOF_WORK').'/manifest.json');
            return is_string($body)&&$opts[CURLOPT_WRITEFUNCTION]($h,$body)===strlen($body);
        }
        return \\curl_exec($h);
    }
    function curl_getinfo($h,$opt) { return $h instanceof \\stdClass && !empty($h->fixture_manifest)?200:\\curl_getinfo($h,$opt); }
    function curl_close($h) { if (!($h instanceof \\stdClass && !empty($h->fixture_manifest))) { \\curl_close($h); } }
}
'''.replace('NAMESPACE',ns).replace('COMPONENT',component).replace('PROVIDER',provider)+s[end:]
# WP HTTP fixture permits exactly the live product release metadata endpoint.
rep("            if (!isset(self::$routes[$url])) {", """            if ($url==='https://api.github.com/repositories/'.getenv('VF_PRODUCT_ID').'/releases/tags/v'.getenv('VF_TARGET_VERSION')) {
                if (($args['headers']['Authorization']??'')!=='Bearer '.getenv('VF_PRIVATE_READ_TOKEN') ||
                    ($args['redirection']??-1)!==0 || ($args['sslverify']??false)!==true) {
                    throw new \\RuntimeException('LIVE_RELEASE_HTTP_BOUNDARY');
                }
                self::$calls[]=$url; return $pre;
            }
            if (!isset(self::$routes[$url])) {""")
if n=='102':
    rep("VF_OPS_VERSION==='1.21.1119'","VF_OPS_VERSION==='"+old+"'")
    rep("assert102state('1.21.1119');","assert102state('"+old+"');")
# Replace synthetic offer and synthetic denial/failure sections for this success-only lane.
start=s.index("    $channel=['id'=>$cid")
end=s.index("    if ($mode==='failure') {",start)
s=s[:start]+"""    $manifest=json_decode(file_get_contents(getenv('VF_PROOF_WORK').'/manifest.json'),true,512,JSON_THROW_ON_ERROR);
    CHECK($permanent&&$manifest['target_version']===$target&&$manifest['from_versions']===[$version],'EXACT_PERMANENT_DRAFT');
    $bulkSeen=false; $stagedSeen=false; $expected='';
    add_filter('upgrader_pre_download',static function($reply,$package,$upgrader,$extra) use (&$bulkSeen,&$expected) {
        if (($extra['plugin']??'')==='SLUG' && empty($extra['type']) && $package===$expected) { $bulkSeen=true; }
        return $reply;
    },8,4);
    add_filter('upgrader_pre_download',static function($reply,$package,$upgrader,$extra) use (&$stagedSeen,$meta) {
        if (($extra['plugin']??'')==='SLUG'&&is_string($reply)&&is_file($reply)&&filesize($reply)===$meta['asset_bytes']&&hash_file('sha256',$reply)===$meta['asset_sha256']) { $stagedSeen=true; }
        return $reply;
    },99,4);
    if (getenv('VF_PRODUCT_ID')!==(string)$pid) throw new RuntimeException('PIN_MISMATCH');
""".replace('CHECK',check).replace('SLUG',slug)+s[end:]
bulk="""    delete_site_transient('update_plugins');
    CLEAR_CACHE;
    wp_update_plugins();
    $offers=get_site_transient('update_plugins');
    $offer=$offers->response['SLUG']??null;
    CHECK(is_object($offer)&&$offer->new_version===$target,'REAL_NATIVE_DISCOVERY');
    $expected=EXPECTED;
    CHECK($offer->package===$expected,'EXACT_PERMANENT_OFFER_LOCATOR');
    $u=new Plugin_Upgrader(new Bulk_Plugin_Upgrader_Skin());
    $results=$u->bulk_upgrade(['SLUG']);
    $ok=is_array($results)&&!empty($results['SLUG'])&&!is_wp_error($results['SLUG']);
    CHECK($bulkSeen,'REAL_WP_BULK_CONTEXT');
    CHECK($stagedSeen,'ACTUAL_DOWNLOADED_ZIP_SHA_AND_BYTES');
    foreach (['DRAFT_MANIFEST',$api.'/repositories/'.$cid,$api.'/repositories/'.$pid,
        $api.'/repositories/'.$pid.'/releases/tags/v'.$target,
        $api.'/repositories/'.$pid.'/git/ref/tags/v'.$target,
        $api.'/repositories/'.$pid.'/git/commits/'.$manifest['release_product_commit'],
        $api.'/repositories/'.$pid.'/releases/assets/'.$manifest['asset_id']] as $url) {
        CHECK(in_array($url,PROVIDER::$calls,true),'REQUIRED_PROVIDER_ROUTE');
    }
    CHECK($ok,'REAL_BULK_RESULT');
"""
bulk=bulk.replace('CLEAR_CACHE','VF_Ops_Update_Source_V1::clear_cache()' if n=='102' else 'VF_M3U8_Update_Source_V1::clear_cache()').replace('SLUG',slug).replace('CHECK',check).replace('PROVIDER',provider).replace('EXPECTED',"'https://updates.invalid/vf-ops/native-package.zip?offer='.hash('sha256',json_encode($manifest,JSON_THROW_ON_ERROR))" if n=='102' else "$api.'/repositories/'.$pid.'/releases/assets/'.$manifest['asset_id']")
if n=='102':
    rep("    $result=vf_ops_wp_update_execute_v1();",bulk+"    $result=['ok'=>$ok];")
else:
    rep("    $offer=discover103();\n    check103(is_object($offer)&&$offer->new_version===$target,'NATIVE_DISCOVERY');\n    $result=upgrade103();",bulk+"    $result=$ok;")
pathlib.Path(out).write_text(s)
