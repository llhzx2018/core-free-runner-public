"""Transient test-only adaptation of the existing private acceptance fixture.
No product code changes. Exact candidate manifests and real downloaded metadata/bytes
are replayed at the provider boundary because the draft channel is not yet live."""
import sys, pathlib
n,src,work=sys.argv[1:]
p=pathlib.Path(work)
s=pathlib.Path(src).read_text()
assert n in ('102','103')
def replace(old,new):
    global s
    assert s.count(old)==1, 'fixture anchor mismatch'
    s=s.replace(old,new,1)
# Retain prior seed, preservation, package gate and backup/recovery assertions.
# Supply actual published metadata and exact candidate content instead of synthetic offers.
replace("    $asset=['id'=>101,", "    $asset=['id'=>101,")
replace("    if (!$permanent) {", """    $proofDir=(string)getenv('VF_BULK_FIXTURE_DIR');
    $channel=json_decode(file_get_contents($proofDir.'/channel.json'),true,512,JSON_THROW_ON_ERROR);
    $product=json_decode(file_get_contents($proofDir.'/product.json'),true,512,JSON_THROW_ON_ERROR);
    $release=json_decode(file_get_contents($proofDir.'/release.json'),true,512,JSON_THROW_ON_ERROR);
    $manifest=json_decode(file_get_contents($proofDir.($permanent?'/permanent.json':'/legacy.json')),true,512,JSON_THROW_ON_ERROR);
    $asset=null;
    foreach($release['assets'] as $a) { if($a['name']===$manifest['asset_name']) {$asset=$a;break;} }
    if (!$asset) throw new RuntimeException('EXACT_ASSET_MISSING');
    if (!$permanent) {""")
if n=='102':
    replace("        $manifest+=['package_id'=>'vf-tools-ops','runtime_file_count'=>$meta['runtime_files'],'runtime_fingerprint_sha256'=>$meta['runtime_fingerprint']];","        // Exact candidate manifest already loaded.")
replace("        $asset['url']=$api.'/repos/'.$newProduct.'/releases/assets/101';$release['assets']=[$asset];","        // Preserve actual canonical asset URL and actual release metadata.")
# Add exact same-version permanent baseline with actual stable ID routes; no future version.
marker="    if ($mode==='failure') {"
baseline="""    if ($mode==='baseline') {
        $c=$api.'/repositories/'.$cid; $p=$api.'/repositories/'.$pid;
        $manifestUrl=$c.'/contents/projects/COMPONENT-PERMANENT.json?ref=main';
        PROVIDER::$routes=[
            $c=>$json($channel),$api.'/repos/'.$newCore=>$json($channel),$manifestUrl=>$json($manifest),
            $p=>$json($product),$api.'/repos/'.$newProduct=>$json($product),
            $p.'/releases/tags/v'.$target=>$json($release),
            $p.'/git/ref/tags/v'.$target=>$json(['ref'=>'refs/tags/v'.$target,'object'=>['type'=>'commit','sha'=>$manifest['release_product_commit']]]),
            $p.'/git/commits/'.$manifest['release_product_commit']=>$json(['sha'=>$manifest['release_product_commit'],'tree'=>['sha'=>$manifest['release_product_tree']]])
        ];
        delete_site_transient('update_plugins');
        wp_update_plugins();
        $transient=get_site_transient('update_plugins');
        CHECK(empty($transient->response['SLUG']),'PERMANENT_BASELINE_NO_FALSE_UPDATE');
        CHECK(in_array($manifestUrl,PROVIDER::$calls,true),'PERMANENT_NUMERIC_CHANNEL_READ');
        CHECK(in_array($c,PROVIDER::$calls,true),'PERMANENT_CHANNEL_IDENTITY_READ');
        STATE($version);
        echo "APPNUM_PERMANENT_BASELINE=PASS\\n"; return;
    }
"""
# Insert before synthetic future-version branch, rather than after it mutates metadata.
anchor="    } else {\n        // Next version is a fixture only; never presented as an official release."
baseline=baseline.replace("COMPONENT",'S01-C02' if n=='102' else 'S01-C03').replace("PROVIDER",'App'+n+'FixtureProvider').replace("CHECK",'check'+n).replace("STATE",'assert'+n+'state').replace("SLUG",'vf-ops/vf-ops.php' if n=='102' else 'vf-tool-m3u8/vf-tool-m3u8.php').replace("APPNUM",'APP'+n)
replace(anchor,"    }\n"+baseline+"\n    if ($permanent) {\n        // Next version is a fixture only; never presented as an official release.")
# Require the real bulk hook context and actual canonical URL; observe, never override.
slug='vf-ops/vf-ops.php' if n=='102' else 'vf-tool-m3u8/vf-tool-m3u8.php'
bulk="""    $bulkSeen=false;
    add_filter('upgrader_pre_download',static function($reply,$package,$upgrader,$extra) use (&$bulkSeen,$asset) {
        if (($extra['plugin']??'')==='SLUG' && empty($extra['type']) && $package===$asset['url']) { $bulkSeen=true; }
        return $reply;
    },8,4);
    delete_site_transient('update_plugins');
    wp_update_plugins();
    $offers=get_site_transient('update_plugins');
    $offer=$offers->response['SLUG']??null;
    CHECK(is_object($offer)&&$offer->new_version===$target&&$offer->package===$asset['url'],'EXACT_NATIVE_DISCOVERY');
    $u=new Plugin_Upgrader(new Bulk_Plugin_Upgrader_Skin());
    $bulk=$u->bulk_upgrade(['SLUG']);
    CHECK($bulkSeen,'REAL_BULK_CONTEXT_AND_CANONICAL_PATH');
    $result=is_array($bulk)&&!empty($bulk['SLUG'])&&!is_wp_error($bulk['SLUG']);
"""
bulk=bulk.replace('SLUG',slug).replace('CHECK','check'+n)
if n=='102':
    replace("    $result=vf_ops_wp_update_execute_v1();",bulk+"    $result=['ok'=>$result];")
else:
    replace("    $result=upgrade103();",bulk)
(p/'bulk.php').write_text(s)
