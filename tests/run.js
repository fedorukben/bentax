const fs=require('fs');const load=f=>{const h=fs.readFileSync(f,'utf8');const a=h.indexOf('<script>/* BenTax engine')+8;const m={exports:{}};new Function('module','window',h.slice(a,h.indexOf('</script>',a)))(m,undefined);return m.exports};
const T=load(process.argv[2]);const cases=JSON.parse(fs.readFileSync(process.argv[3]));
console.log(JSON.stringify(cases.map(s=>{const st=T.blankState();Object.assign(st.meta,s.meta);st.slips=s.slips;st.values=s.values;const r=T.evaluate(st);T.review(st,r);return r.value})));
