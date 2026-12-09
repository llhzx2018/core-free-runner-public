<?php
declare(strict_types=1);
// Synthetic upstream responses only. Real WordPress, native updater, original issued ZIP.
namespace {
final class App101Fixture {
    const AUTH='isolated-app101-option-fixture-only';
    public static array $routes=[];
    public static function response($url,$headers) {
        if(!isset(self::$routes[$url]))throw new \RuntimeException('UNEXPECTED_ROUTE');
        $auth=array_values(array_filter($headers,fn($h)=>stripos($h,'Authorization:')===0));
        if($auth!==(str_starts_with($url,'https://api.github.com/')?['Authorization: Bearer '.self::AUTH]:[]))
            throw new \RuntimeException('AUTH_BOUNDARY');
        return self::$routes[$url];
    }
    public static function execute($h) {
        if(($h->opts[CURLOPT_FOLLOWLOCATION]??null)!==false || ($h->opts[CURLOPT_SSL_VERIFYPEER]??null)!==true || ($h->opts[CURLOPT_SSL_VERIFYHOST]??null)!==2)
            throw new \RuntimeException('TLS_BOUNDARY');
        [$h->status,$body,$location]=self::response($h->url,$h->opts[CURLOPT_HTTPHEADER]??[]);
        if($location!==null)($h->opts[CURLOPT_HEADERFUNCTION])($h,'Location: '.$location."\r\n");
        return ($h->opts[CURLOPT_WRITEFUNCTION])($h,$body)===strlen($body);
    }
}}
namespace VFTheme\Consumer_vf_tools_theme {
    function curl_init($url){return (object)['url'=>$url,'opts'=>[],'status'=>0];}
    function curl_setopt_array($h,$opts){$h->opts=$opts;return true;}
    function curl_exec($h){return \App101Fixture::execute($h);}
    function curl_getinfo($h,$opt){return $h->status;}
    function curl_close($h){}
}
namespace {
ini_set('display_errors','0');error_reporting(E_ERROR|E_PARSE);
function need($ok,$reason){if(!$ok)throw new RuntimeException($reason);}
function pass($name){echo 'APP101_'.$name."=PASS\n";}
function ver(){wp_clean_themes_cache(false);return (string)wp_get_theme('vf-tools-theme')->get('Version');}
function same_zip($file){
    $z=new ZipArchive();if($z->open($file)!==true)return false;
    try{
        $root=get_theme_root('vf-tools-theme').'/vf-tools-theme';
        for($i=0;$i<$z->numFiles;$i++){
            $n=$z->getNameIndex($i);if(str_ends_with($n,'/'))continue;
            if(!str_starts_with($n,'vf-tools-theme/'))return false;
            $p=$root.'/'.substr($n,strlen('vf-tools-theme/'));
            if(!is_file($p)||hash_file('sha256',$p)!==hash('sha256',$z->getFromIndex($i)))return false;
        }
        return true;
    }finally{$z->close();}
}
function retained(){
    need(get_stylesheet()==='vf-tools-theme','ACTIVE_THEME');
    need(get_option('vf_private_update_credential_v1')===App101Fixture::AUTH,'CREDENTIAL_OPTION');
    need(VF_WP_Update_Credential_V1::get_secret()===App101Fixture::AUTH,'CREDENTIAL_READBACK');
    need((VF_WP_Update_Credential_V1::redacted_status()['secret']??'')==='REDACTED','REDACTION');
    need(get_theme_mod('app101_customizer_canary')==='keep','CUSTOMIZER');
    need(get_option('app101_test_business_option')===['value'=>42],'BUSINESS_OPTION');
    $p=get_post((int)get_option('app101_test_post'));
    need($p instanceof WP_Post&&$p->post_content==='isolated business data','BUSINESS_POST');
}
function routes($from,$to,$bytes,$permanent,$corrupt=false){
    $api='https://api.github.com';$core=$api.'/repositories/1334867234';$prod=$api.'/repositories/1332775599';
    $co=$api.'/repos/llhzx2018/core-updates';$cn=$api.'/repos/llhzx2018/system-updates';
    $po=$api.'/repos/llhzx2018/vf-tools-theme';$pn=$api.'/repos/llhzx2018/app-wp-theme';
    $json=fn($v)=>[200,json_encode($v,JSON_THROW_ON_ERROR),null];
    $m=['schema_version'=>'wp-component-1.0','project_id'=>'S01','component_id'=>'S01-C01',
        'component_type'=>'THEME','package_slug'=>'vf-tools-theme','enabled'=>true,'target_version'=>$to,
        'from_versions'=>[$from],'repository'=>'llhzx2018/vf-tools-theme','release_tag'=>'v'.$to,
        'asset_name'=>'vf-tools-theme_V'.$to.'.zip','asset_bytes'=>strlen($bytes),'asset_sha256'=>hash('sha256',$bytes),
        'schema_from'=>'N/A','schema_to'=>'N/A','minimum_wordpress'=>'6.5','minimum_php'=>'8.2',
        'backup_required'=>true,'rollback_supported'=>true,'runtime_contract'=>'VF_WP_COMPONENT_RUNTIME_AUTHORITY_V1',
        'released_at'=>'2026-12-09T00:00:00Z'];
    if($permanent)$m+=['identity_mode'=>'permanent-v1','repository_id'=>1332775599,'channel_repository_id'=>1334867234,
        'release_id'=>700001,'asset_id'=>900001,'release_product_commit'=>str_repeat('a',40),'release_product_tree'=>str_repeat('b',40)];
    $c=['id'=>1334867234,'full_name'=>'llhzx2018/system-updates','private'=>true,'default_branch'=>'main'];
    $p=['id'=>1332775599,'full_name'=>'llhzx2018/app-wp-theme','private'=>true,'default_branch'=>'main'];
    $url=($permanent?$prod:$pn).'/releases/assets/900001';
    $rel=['id'=>700001,'tag_name'=>'v'.$to,'draft'=>false,'prerelease'=>false,'assets'=>[
        ['id'=>900001,'name'=>$m['asset_name'],'size'=>strlen($bytes),'state'=>'uploaded','url'=>$url,'digest'=>'sha256:'.$m['asset_sha256']]]];
    $r=[$core=>$json($c),$cn=>$json($c),$prod=>$json($p),$pn=>$json($p)];
    if($permanent){
        $cdn='https://release-assets.githubusercontent.com/app101-fixture.zip';
        $r+=[$core.'/contents/projects/S01-C01-PERMANENT.json?ref=main'=>$json($m),
             $prod.'/releases/tags/v'.$to=>$json($rel),
             $prod.'/git/ref/tags/v'.$to=>$json(['ref'=>'refs/tags/v'.$to,'object'=>['type'=>'commit','sha'=>str_repeat('a',40)]]),
             $prod.'/git/commits/'.str_repeat('a',40)=>$json(['sha'=>str_repeat('a',40),'tree'=>['sha'=>str_repeat('b',40)]]),
             $url=>[302,'',$cdn],$cdn=>[200,$corrupt?str_repeat('x',strlen($bytes)):$bytes,null]];
    }else{
        $s='/contents/projects/S01-C01.json?ref=main';
        $r+=[$co.$s=>[301,'',null],$cn.$s=>$json($m),$po.'/releases/tags/v'.$to=>[301,'',null],
             $pn.'/releases/tags/v'.$to=>$json($rel),$url=>[200,$bytes,null]];
    }
    App101Fixture::$routes=$r;
}
function offer($target){
    VF_Theme_Update_Client_V1::clear_cache();delete_site_transient('update_themes');
    set_site_transient('update_themes',(object)['response'=>[],'checked'=>['vf-tools-theme'=>ver()],'last_checked'=>time()]);
    $v=get_site_transient('update_themes')->response['vf-tools-theme']??null;
    need(is_array($v)&&($v['new_version']??'')===$target,'NATIVE_OFFER');
}
function up(){return (new Theme_Upgrader(new Automatic_Upgrader_Skin()))->upgrade('vf-tools-theme',['clear_update_cache'=>false]);}
$mode=$argv[1]??'UNKNOWN';$t=getenv('APP101_TEST_ROOT');
try{
    need(is_file($t.'/hostwp/wp-load.php')&&is_dir($t.'/stage'),'DISPOSABLE_WP');
    need(getenv('VF_PRIVATE_READ_TOKEN')===false&&getenv('GH_TOKEN')===false,'NO_REAL_CREDENTIAL');
    define('FS_METHOD','direct');define('VF_UPDATE_RECOVERY_DIR',$t.'/recovery');define('WP_TEMP_DIR',$t.'/stage');
    $_SERVER['HTTP_HOST']='127.0.0.1';$_SERVER['SERVER_NAME']='127.0.0.1';$_SERVER['REQUEST_METHOD']='GET';
    require $t.'/hostwp/wp-load.php';
    require_once ABSPATH.'wp-admin/includes/admin.php';
    require_once ABSPATH.'wp-admin/includes/class-wp-upgrader.php';
    wp_set_current_user(1);
    add_filter('pre_http_request',function($pre,$args,$url){
        if(!isset(App101Fixture::$routes[$url]))return new WP_Error('isolated_http_denied');
        $headers=[];foreach(($args['headers']??[])as $k=>$v)$headers[]=$k.': '.$v;
        [$code,$body,$loc]=App101Fixture::response($url,$headers);$file=null;
        if(!empty($args['stream'])&&$code===200){
            $file=$args['filename'];need(file_put_contents($file,$body)===strlen($body),'STREAM_WRITE');$body='';
        }
        return ['headers'=>$loc===null?[]:['location'=>$loc],'body'=>$body,'response'=>['code'=>$code,'message'=>'fixture'],'cookies'=>[],'filename'=>$file];
    },1,3);
    $old=$t.'/old.zip';$next=$t.'/candidate.zip';$future=$t.'/future-fixture.zip';$slug='vf-tools-theme';
    if($mode==='baseline'){
        need(ver()==='1.35.229'&&same_zip($old),'ORIGINAL_INSTALL');
        switch_theme($slug);update_option('vf_private_update_credential_v1',App101Fixture::AUTH,false);
        set_theme_mod('app101_customizer_canary','keep');update_option('app101_test_business_option',['value'=>42],false);
        $id=wp_insert_post(['post_title'=>'Isolated APP101 record','post_content'=>'isolated business data','post_status'=>'publish'],true);
        need(is_int($id)&&$id>0,'SEED_POST');update_option('app101_test_post',$id,false);
        pass('ORIGINAL_ISSUED_THEME_ACTIVE');
    }elseif($mode==='legacy'){
        need(ver()==='1.35.229'&&same_zip($old),'UNMODIFIED_OLD');retained();
        need(VF_Theme_Runtime_Authority_V1::verify('1.35.229',get_theme_root($slug).'/'.$slug)===true,'OLD_RUNTIME');
        routes('1.35.229','1.35.230',file_get_contents($next),false);offer('1.35.230');pass('LEGACY_NATIVE_DISCOVERY');
        $v=up();need(!is_wp_error($v)&&$v!==false&&$v!==null,'LEGACY_UPGRADER');
        need(ver()==='1.35.230'&&same_zip($next),'LEGACY_TARGET_BYTES');retained();pass('LEGACY_NATIVE_UPGRADE_AND_DATA');
    }elseif(in_array($mode,['deny','fault','permanent'],true)){
        need(ver()==='1.35.230'&&same_zip($next),'PERMANENT_BASELINE');retained();
        need(VF_Theme_Runtime_Authority_V1::verify('1.35.230',get_theme_root($slug).'/'.$slug)===true,'PERMANENT_RUNTIME');
        routes('1.35.230','1.35.231',file_get_contents($future),true,$mode==='deny');offer('1.35.231');
        if($mode==='fault')add_filter('upgrader_post_install',function($response,$hook,$result){
            if(is_wp_error($response)||($hook['theme']??'')!=='vf-tools-theme')return $response;
            $path=get_theme_root('vf-tools-theme').'/vf-tools-theme/style.css';
            $changed=preg_replace('/^Version: 1\.35\.231$/m','Version: 1.35.999',file_get_contents($path),1,$n);
            need($n===1&&file_put_contents($path,$changed)===strlen($changed),'FAULT_INJECTION');
            wp_clean_themes_cache(false);return $response;
        },8,3);
        $v=up();$status=VF_Theme_Update_Client_V1::status();
        if($mode!=='permanent'){
            need(is_wp_error($v)||$v===false,'EXPECTED_FAILURE');
            need(ver()==='1.35.230'&&same_zip($next),'FAILURE_RESTORED_BYTES');retained();
            if($mode==='deny'){need(($status['state']??'')==='PACKAGE_BLOCKED','DENIAL_STATUS');pass('CORRUPT_PACKAGE_DENIAL');}
            else{need(($status['state']??'')==='POST_UPDATE_VERIFY_FAILED'&&($status['rollback']??'')==='PASS','RECOVERY_STATUS');pass('POST_INSTALL_FAILURE_RECOVERY');}
        }else{
            need(!is_wp_error($v)&&$v!==false&&$v!==null,'PERMANENT_UPGRADER');
            need(ver()==='1.35.231'&&same_zip($future),'PERMANENT_TARGET_BYTES');retained();
            need(($status['state']??'')==='UPDATE_VERIFIED','PERMANENT_STATUS');
            $r=VF_Theme_Update_Client_V1::recovery();
            need(($r['source_version']??'')==='1.35.230'&&($r['target_version']??'')==='1.35.231'&&is_file($r['path']??'')&&hash_file('sha256',$r['path'])===($r['sha256']??''),'RECOVERY_RECORD');
            pass('PERMANENT_NATIVE_UPGRADE_AND_DATA');
        }
    }elseif($mode==='restore'){
        need(ver()==='1.35.231'&&same_zip($future),'RESTORE_BASELINE');retained();
        need($GLOBALS['vf_theme_update_client_v1']->restore_latest_recovery()===true,'RESTORE_RESULT');
        need(ver()==='1.35.230'&&same_zip($next),'RESTORED_BYTES');retained();pass('NATIVE_SOURCE_RESTORE_AND_DATA');
    }elseif($mode==='verify'){
        need(ver()==='1.35.230'&&same_zip($next),'REBOOT_BYTES');retained();
        need(VF_Theme_Runtime_Authority_V1::verify('1.35.230',get_theme_root($slug).'/'.$slug)===true,'REBOOT_RUNTIME');
        pass('RESTORED_RUNTIME_REBOOT');
    }else throw new RuntimeException('UNKNOWN_MODE');
}catch(Throwable $e){
    $code=$e instanceof RuntimeException&&preg_match('/^[A-Z0-9_]+$/D',$e->getMessage())?$e->getMessage():'RUNTIME';
    fwrite(STDERR,'APP101_WP_NATIVE=FAIL;PHASE='.strtoupper($mode).';CODE='.$code.';LINE='.$e->getLine()."\n");exit(1);
}}
