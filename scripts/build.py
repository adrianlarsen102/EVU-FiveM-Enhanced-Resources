#!/usr/bin/env python3
"""Build a NEW standalone AMP resource tree. No server or GitHub writes."""
import argparse, hashlib, json, re, shutil, subprocess, tempfile, urllib.request, zipfile
from pathlib import Path, PurePosixPath
ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'cfx': ('https://github.com/citizenfx/cfx-server-data.git', 'master'),
    'core': ('https://github.com/esx-framework/esx-core.git', 'main'),
    'addons': ('https://github.com/esx-framework/ESX-Legacy-Addons.git', 'main'),
    'voice': ('https://github.com/AvarianKnight/pma-voice.git', 'main'),
}
OX_URL = 'https://github.com/overextended/oxmysql/releases/download/v2.14.3/oxmysql.zip'

def git(*args):
    return subprocess.check_output(['git', *map(str,args)], text=True).strip()

def checkout(name, temp, old):
    url, branch = SOURCES[name]
    target = temp / name
    target.mkdir()
    git('-C', target, 'init', '-q')
    ref = old[name]['commit'] if old else 'refs/heads/' + branch
    if old and (old[name]['url'] != url or not re.fullmatch(r'[0-9a-f]{40}', ref)):
        raise ValueError('Invalid lock for ' + name)
    git('-C', target, 'fetch', '--depth=1', url, ref)
    git('-C', target, 'checkout', '--detach', 'FETCH_HEAD')
    sha = git('-C', target, 'rev-parse', 'HEAD')
    if old and sha != ref:
        raise ValueError('Commit mismatch: ' + name)
    # Check actual gitlinks, not stale declarations in .gitmodules.
    # Only selected paths enter the distribution; never fetch unreviewed submodules.
    selected = {
        'cfx': ('resources/[managers]/spawnmanager',),
        'core': ('[core]', '[SQL]/legacy.sql'),
        'addons': ('[esx_addons]',),
        'voice': ('',),
    }[name]
    entries = subprocess.check_output(
        ['git', '-C', str(target), 'ls-tree', '-r', '-z', 'HEAD']
    )
    for entry in entries.split(b'\0'):
        if not entry:
            continue
        meta, raw_path = entry.split(b'\t', 1)
        if meta.split()[0] != b'160000':
            continue
        path = raw_path.decode('utf-8', errors='surrogateescape')
        if any(not root or path == root or path.startswith(root + '/') or
               root.startswith(path + '/') for root in selected):
            raise ValueError('Review required upstream submodule: ' + name + '/' + path)
        print('Ignoring submodule outside selected resources:', name + '/' + path)
    return target, {'url': url, 'commit': sha}

def copy_tree(src, dst):
    if not src.is_dir():
        raise ValueError('Missing source directory: ' + str(src))
    if any(p.is_symlink() for p in src.rglob('*') if '.git' not in p.parts):
        raise ValueError('Review upstream symlinks: ' + str(src))
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns('.git', '.github'))

def unzip_safe(archive, out):
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            p = PurePosixPath(info.filename)
            if p.is_absolute() or '..' in p.parts or '\\' in info.filename or ':' in info.filename or (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError('Unsafe ZIP entry: ' + info.filename)
        z.extractall(out)

def patch_core_manifests(core):
    # Direct imports require explicit dependency declarations.
    additions = {
        'esx_identity': ('esx_lib','oxmysql'),
        'esx_menu_default': ('esx_lib',),
        'esx_menu_dialog': ('esx_lib',),
        'esx_multicharacter': ('esx_lib','oxmysql'),
        'esx_notify': ('es_extended',),
        'esx_progressbar': ('esx_lib','es_extended'),
        'esx_skin': ('esx_lib','oxmysql'),
        'esx_textui': ('es_extended',),
        'skinchanger': ('es_extended',),
    }
    for name, deps in additions.items():
        path = core/name/'fxmanifest.lua'
        source = path.read_text(encoding='utf-8')
        if name == 'esx_progressbar':
            before = "shared_script '@esx_lib/imports.lua'\nclient_scripts { 'Progress.lua' }\nshared_script '@es_extended/imports.lua'"
            after = "shared_script '@esx_lib/imports.lua'\nshared_script '@es_extended/imports.lua'\nclient_scripts { 'Progress.lua' }"
            if before in source:
                source = source.replace(before, after, 1)
            elif after not in source:
                raise ValueError('Review changed upstream esx_progressbar manifest')
        declared = set()
        for match in re.finditer(r"(?m)^\s*dependencies\s*\{([^}]+)\}|^\s*dependency\s+['\"]([^'\"]+)['\"]", source):
            if match.group(2):
                declared.add(match.group(2))
            else:
                declared.update(re.findall(r"['\"]([^'\"]+)['\"]", match.group(1)))
        missing = [dep for dep in deps if dep not in declared]
        if missing:
            source = source.rstrip() + "\n\n-- EVU: explicitly declare directly imported resources.\n"
            source += "".join("dependency '"+dep+"'\n" for dep in missing)
        path.write_text(source, encoding='utf-8')

def patch_lua55(res):
    # EVU-BUG-002: Lua 5.5 generic for-loop variables are read-only.
    # Exact replacements; fail closed if an upstream change requires review.
    patches = [
    [
        "[framework]/esx_lib/imports/table/shared.lua",
        "        for k,v in pairs(tbl) do\n           if type(k) ~= 'number' then k = '\"'..k..'\"' end\n           s = s .. '['..k..'] = ' .. xLib.table.dump(v) .. ','",
        "        for rawKey,v in pairs(tbl) do\n           local k = rawKey\n           if type(k) ~= 'number' then k = '\"'..k..'\"' end\n           s = s .. '['..k..'] = ' .. xLib.table.dump(v) .. ','"
    ],
    [
        "[framework]/es_extended/shared/modules/debug.lua",
        "        for k, v in pairs(table) do\n            if type(k) ~= \"number\" then\n                k = '\"' .. k .. '\"'\n            end\n            for _ = 1, nb, 1 do\n                s = s .. \"    \"\n            end\n            s = s .. \"[\" .. k .. \"] = \" .. ESX.DumpTable(v, nb + 1) .. \",\\n\"",
        "        for rawKey, v in pairs(table) do\n            local k = rawKey\n            if type(k) ~= \"number\" then\n                k = '\"' .. k .. '\"'\n            end\n            for _ = 1, nb, 1 do\n                s = s .. \"    \"\n            end\n            s = s .. \"[\" .. k .. \"] = \" .. ESX.DumpTable(v, nb + 1) .. \",\\n\""
    ],
    [
        "[framework]/es_extended/server/modules/vehicle/types.lua",
        "    for model, vehicleType in pairs(decoded.types) do\n        model = tonumber(model)",
        "    for rawModel, vehicleType in pairs(decoded.types) do\n        local model = tonumber(rawModel)"
    ],
    [
        "[esx_addons]/esx_joblisting/server/main.lua",
        "        for key, value in pairs(data.stats) do\n            if count >= 64 then\n                break\n            end\n\n            if type(key) ~= 'string' then\n                key = tostring(key)\n            end",
        "        for rawKey, value in pairs(data.stats) do\n            if count >= 64 then\n                break\n            end\n\n            local key = rawKey\n            if type(key) ~= 'string' then\n                key = tostring(key)\n            end"
    ]
]
    for rel, before, after in patches:
        path = res / rel
        source = path.read_text(encoding='utf-8')
        if source.count(before) == 1 and after not in source:
            path.write_text(source.replace(before, after, 1), encoding='utf-8')
        elif source.count(before) == 0 and source.count(after) == 1:
            continue
        else:
            raise ValueError('Review Lua 5.5 patch for ' + rel)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output', type=Path, help='New directory; must not exist')
    ap.add_argument('--lock', type=Path, help='Reuse a previously generated versions.lock.json')
    a = ap.parse_args()
    out = a.output.resolve()
    if out.exists() or out == ROOT or ROOT in out.parents:
        ap.error('Use a new directory outside the starter directory')
    out.parent.mkdir(parents=True, exist_ok=True)
    old = json.loads(a.lock.read_text()) if a.lock else None
    with tempfile.TemporaryDirectory(prefix='evu-build-', dir=out.parent) as td:
        temp = Path(td); staged = temp/'output'; staged.mkdir()
        for p in ('scripts','config','resources','database'):
            copy_tree(ROOT/p, staged/p)
        # Preserve issue templates without importing any workflow files.
        (staged/'.github').mkdir()
        copy_tree(ROOT/'.github'/'ISSUE_TEMPLATE', staged/'.github'/'ISSUE_TEMPLATE')
        for p in ('README.md','.gitignore','THIRD_PARTY.md','CHANGELOG.md'):
            shutil.copy2(ROOT/p, staged/p)
        lock = {}; repos = {}
        for name in SOURCES:
            repos[name], lock[name] = checkout(name,temp,old)
            notices = staged/'third-party'/name; notices.mkdir(parents=True)
            for p in repos[name].iterdir():
                if p.is_file() and p.name.lower().startswith(('license','copying','notice','readme','copyright')):
                    shutil.copy2(p,notices/p.name)
        res = staged/'resources'
        # ESX forbids mapmanager. Chat is supplied by the FXServer runtime.
        copy_tree(repos['cfx']/'resources'/'[managers]'/'spawnmanager',res/'[cfx-default]'/'spawnmanager')
        copy_tree(repos['core']/'[core]',res/'[core]')
        framework = res/'[framework]'
        framework.mkdir()
        for name in ('esx_lib','es_extended'):
            (res/'[core]'/name).rename(framework/name)
        patch_core_manifests(res/'[core]')
        copy_tree(repos['addons']/'[esx_addons]',res/'[esx_addons]')
        patch_lua55(res)
        copy_tree(repos['voice'],res/'[standalone]'/'pma-voice')
        shutil.copy2(repos['core']/'[SQL]'/'legacy.sql',staged/'database'/'legacy.sql')
        archive=temp/'oxmysql.zip'
        with urllib.request.urlopen(OX_URL,timeout=120) as response, archive.open('wb') as f:
            shutil.copyfileobj(response,f)
        digest=hashlib.sha256(archive.read_bytes()).hexdigest()
        if old and (old['oxmysql']['url'] != OX_URL or old['oxmysql']['sha256'] != digest):
            raise ValueError('oxmysql archive differs from lock')
        lock['oxmysql']={'url':OX_URL,'sha256':digest}
        unzip_safe(archive,temp/'ox')
        copy_tree(temp/'ox'/'oxmysql',res/'[database]'/'oxmysql')
        for rel in ('imports/cache/client.lua','resource/cache/client.lua'):
            if not (framework/'esx_lib'/rel).is_file():
                raise ValueError('Missing ESX cache module: '+rel)
        for group,name in [('[framework]','es_extended'),('[framework]','esx_lib'),('[database]','oxmysql'),('[standalone]','pma-voice'),('[evu]','evu_access')]:
            folder=res/group/name
            if not any((folder/m).is_file() for m in ('fxmanifest.lua','__resource.lua')):
                raise ValueError('Missing manifest: '+str(folder))
        (staged/'versions.lock.json').write_text(json.dumps(lock,indent=2)+'\n')
        # No overwrite of existing output or active server directories.
        if out.exists(): raise FileExistsError(out)
        staged.rename(out)
    print('Built:',out,'\nReview source licenses and configuration before publication. Runtime compatibility is untested.')

if __name__=='__main__': main()
