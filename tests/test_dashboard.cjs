// Test the client renderer with a tiny DOM double and no network or external packages.
const { readFileSync } = require("node:fs");
const vm = require("node:vm");
const check = require("node:assert/strict");
const html = readFileSync("mia/index.html", "utf8");
const script = html.split("<script>")[1].split("</script>")[0];
class Element {
  children = [];
  append(node) { this.children.push(node); }
  replaceChildren() { this.children = []; }
  set innerHTML(_) { throw Error("unsafe sink"); }
}
const nodes = {};
const state = {
  nodes: {mia: 1, jeeg: 1}, jobs: [], paused: false, auto: false,
  repos: {"example/repo": {
    issues: [{n: 1, state:"ready", title:"<script>alert(1)</script>"}],
    pulls: [22], runs: [{id:9, status:"failure", name:"CI", sha:"abc"}]
  }}
};
const sandbox = {
  document: {
    createElement: () => new Element(),
    getElementById: id => nodes[id] ??= new Element()
  },
  fetch: async (path, opts) => {
    if (path !== "/state") {
      check.equal(opts.method, "POST");
      check.equal(opts.headers["X-MIA"], "__KEY__");
      state.paused = path === "/pause";
    }
    return {ok:true, json:async () => state};
  },
  setInterval: () => {}
};
vm.runInNewContext(script, sandbox);
setImmediate(async () => {
  check.equal(nodes.counts.children.length, 4);
  check.equal(nodes.repos.children[0].children[2].children[0].textContent, "#1 <script>alert(1)</script>");
  await nodes.switch.onclick();
  await new Promise(resolve => setImmediate(resolve));
  check.equal(nodes.mode.textContent, "In pausa");
  await nodes.switch.onclick();
  await new Promise(resolve => setImmediate(resolve));
  check.equal(nodes.mode.textContent, "Solo monitoraggio");
  state.organizations = {example:{monitored:1, failures:0}};
  Object.assign(state.repos["example/repo"], {monitor:true, archived:true});
  await nodes.refresh.onclick();
  check.match(nodes.repos.children[0].children[0].textContent, /osservazione · archiviato/);
  check.match(nodes.fleet.children[1].children[1].textContent, /1 in osservazione/);
  console.log("Dashboard renderer OK");
});
