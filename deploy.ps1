$ErrorActionPreference = 'Stop'
$stage = Join-Path $PSScriptRoot ('release/'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force "$stage/.vercel","$stage/data/twiggy_genie_v1" | Out-Null
Copy-Item -LiteralPath .vercel/project.json -Destination "$stage/.vercel"
Copy-Item -Recurse -LiteralPath ui -Destination $stage
Copy-Item -LiteralPath app.py,groups.py,planner.py,agent.py,client.py,core.py,server.py,stream.py,index.html,dashboard.html,diagnostic.json,results.json,live.json,public_safety.json,pyproject.toml -Destination $stage
Copy-Item -LiteralPath data/twiggy_genie_v1/dishes.json,data/twiggy_genie_v1/restaurants.json -Destination "$stage/data/twiggy_genie_v1"
if(Test-Path -LiteralPath daytime.json){Copy-Item -LiteralPath daytime.json -Destination $stage}
npx.cmd --yes vercel deploy --cwd $stage --prod --yes
