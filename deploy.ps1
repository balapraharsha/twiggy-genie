param([string]$SourceRepo = $PSScriptRoot)
$ErrorActionPreference = 'Stop'
$revision = git -C $SourceRepo rev-parse --verify HEAD
$sourceTree = git -C $SourceRepo rev-parse 'HEAD^{tree}'
$tree = git -C $PSScriptRoot rev-parse 'HEAD^{tree}'
if (!$revision -or !$tree -or $sourceTree -ne $tree -or (git -C $PSScriptRoot status --porcelain)) {
    throw 'Deployment requires a clean checkout matching the source commit tree.'
}
$stage = Join-Path $PSScriptRoot ('release/'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force "$stage/.vercel","$stage/data/twiggy_genie_v1" | Out-Null
Copy-Item -LiteralPath .vercel/project.json -Destination "$stage/.vercel"
Copy-Item -Recurse -LiteralPath ui -Destination $stage
Copy-Item -LiteralPath app.py,groups.py,planner.py,agent.py,client.py,core.py,server.py,stream.py,index.html,dashboard.html,diagnostic.json,results.json,live.json,public_safety.json,pyproject.toml -Destination $stage
Copy-Item -LiteralPath data/twiggy_genie_v1/dishes.json,data/twiggy_genie_v1/restaurants.json -Destination "$stage/data/twiggy_genie_v1"
if(Test-Path -LiteralPath daytime.json){Copy-Item -LiteralPath daytime.json -Destination $stage}
npx.cmd --yes vercel deploy --cwd $stage --prod --yes --env "RELEASE_COMMIT=$revision"
