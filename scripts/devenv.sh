# source scripts/devenv.sh : môi trường giống hệt trong app
eval "$(node -e '
const P=require("./app/lib/paths.js"),path=require("path"),os=require("os");const L=P.layout({dev:process.cwd(),userData:path.join(os.tmpdir(),"ung-dev")});require("fs").mkdirSync(L.userData,{recursive:true});P.seedCache(L);const e=P.env(L,{PATH:"/usr/bin:/bin"});for(const k in e)if(!/^(HOME)$/.test(k))console.log(`export ${k}=${JSON.stringify(e[k])}`)')"
