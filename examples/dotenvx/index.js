// index.js
require('@dotenvx/dotenvx').config()

console.log('ASM_SECRET', process.env.ASM_SECRET);
console.log('ASM_API_KEY', process.env.ASM_API_KEY);