# Fallback Ripgrep Scan Commands

Use Codebase Memory first. Run these from the repository root (working directory = `<source>` or `<host>`, path `.`) so root-only excludes anchor correctly. Patterns are single-quoted so PowerShell and bash both pass `$` through. A whitelist glob must come before `<EXCL>`. Use these `rg` commands only as fallback or for non-code/template evidence:

```text
EXCL = -g '!**/{node_modules,bower_components,dist,build,target,coverage,vendor,vendors,lib,libs,locale,locales,test,tests,e2e-tests}/**' -g '!/{reports,evidence,openspec,docs,doc}/**' -g '!**/*.min.*' -g '!**/*.{spec,test,e2e}.*'

rg -n <EXCL> 'ng-(app|controller|repeat|model|src|click|change|if|show|hide|include|bind-html)|ui-(view|sref)|angular\.module|\.(controller|component|directive|service|factory|filter)\(|\$(stateProvider|routeProvider|compile)\b' .
rg -n <EXCL> '\$(scope|rootScope|watch|watchCollection|emit|broadcast|http|resource|q|timeout|interval)\b' .
rg -n <EXCL> '\$\(document\)\.ready|\$\(function|\.on\(|\.click\(|\.change\(|\.submit\(|\$\.(ajax|get|post)\(|\.val\(|\.html\(|\.append\(' .
rg -n -g '*.{jsp,jspx,html,htm,ftl,vm}' <EXCL> 'th:(text|if|each|href|src|class|object|field|value|action|replace|insert|fragment|with|unless|switch|case|include|attr|inline)\b|<%@|<jsp:|<c:(if|forEach|choose)|sec:authorize|shiro:|_csrf|\$\{[^}]+\}' .
rg -n -g '*.{jsp,jspx,html,htm,ftl,vm,js}' <EXCL> 'session\.|request\.|window\.|location\.href|setInterval\(|postMessage\(' .
rg -n -g '!**/{node_modules,dist,build,coverage}/**' -g '!**/{package-lock.json,pnpm-lock.yaml,yarn.lock}' 'createApp|createRouter|defineStore|axios|createI18n|proxy|rollupOptions|getPages|element-plus|@opentiny/vue|ant-design-vue|naive-ui|pinia|jquery' .
```

These commands discover candidates only. Read definitions, callers, templates, callbacks, API wrappers, and final consumers before drawing conclusions.
