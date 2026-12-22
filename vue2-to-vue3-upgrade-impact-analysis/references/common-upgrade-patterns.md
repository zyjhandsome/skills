# Common upgrade patterns

Name the matching recipe; never run it in this skill. Record residuals in §10.

## Pattern: Vue CLI → Vite with Vue3

- Detect `@vue/cli-service` / `vue.config.js`
- Name `webpack-to-vite` + Vite Vue3 plugin docs
- Build is **in_scope** and usually `high` or `blocker` if stuck on Webpack-only plugins

## Pattern: Element UI

- `element-ui` has no Vue3 line → `ui` risk `blocker` or `high`
- Name `gogocode-element` + Element Plus migration / breaking-change discussion
- The kit moves in the same cutover as Vue 3 and cannot be sliced off; call out
  「UI 大步」in §3
- Set `visual_acceptance_required=yes` and fill `ui_visual_risk`

## Pattern: Vuex

- Default: Vuex 4 (`store_target: vuex4`). It supports Vue 3 and only the install
  API changes
- Pinia is the long-term recommendation; mention it as a follow-up. Move to it in
  this upgrade only when the user asks, or when the A→B host already uses it
- Name `manual-pinia-or-vuex4`

## Pattern: Filters / $listeners / .sync / event bus

- Mechanical or semi-mechanical; name `gogocode-vue` or `vue-upgrade-tool`
- Event bus `new Vue()` → mitt / provide-inject / store (describe only)

## Pattern: `Vue.prototype.$*`

- Inventory every definition and `this.$*` consumer in §10 (separate rows)
- Name the Vue3 target: `app.config.globalProperties` and/or `provide/inject`
- Do not treat a one-line “has globals” note as complete

## Pattern: External global script + mount timing

- Detect HTML/dynamic script loaders together with `window.X` / `globalThis.X`
  readiness or instance-registry consumers
- These are bare runtime globals, not npm packages and not `Vue.use` plugins
- Name `manual-external-global-script`; record loader ownership, URL/base,
  polling timeout/cleanup, host DOM selector and every consumer
- Static review is necessary but cannot close instance-registration timing:
  require a post-cutover runtime assertion on each applicable lane (loaded,
  ready, instance retrievable, minimal behavior round-trip)
- Auth or routing that prevents the real component from mounting leaves the
  assertion unexecuted; it does not convert it into a static pass

## Pattern: Class components / decorators

- Detect `vue-class-component`, `vue-property-decorator`, `vuex-class`
- Name `manual-class-api`; Options rewrite is **not** a Composition-API 全仓重写
- If the only path is a full `<script setup>` rewrite, mark that rewrite「另立项」and keep this packet on behavior-preserving conversion

## Pattern: `vue-i18n` v8

- v8 `Vue.use(VueI18n)` / `this.$i18n` → v9 `createI18n`
- Default `i18n_mode: legacy`, which keeps `$t` calls as they are. First confirm
  the pinned major still supports legacy mode
- Name `manual-i18n`; keep locale fallback in §8

## Pattern: Functional components / JSX

- Vue 2 `{ functional: true }` / template `functional` and JSX render functions break
- Name `gogocode-vue` and/or `manual-jsx`; record `h` import and fragment behavior

## Pattern: Already on Vite + Vue2

- `vite-plugin-vue2` is transitional; Vue3 uses `@vitejs/plugin-vue`
- Still recommend dropping Vue2 Vite plugin in the same upgrade batch

## Pattern: Microfrontend host

- If this workspace is a qiankun / Module Federation sub-app, upgrade it in place
  like any other (`direct-vue3`) and record the host integration as a risk:
  lifecycle exports, public path, shared dependencies, style isolation. Name one
  §8 validation that mounts it inside the real host
- If it is the host shell, list the sub-apps that share its Vue instance: a
  shared `vue` 2.x external breaks them at the cutover
