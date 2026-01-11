const { execSync } = require('child_process');

// Main logo - 3D style
console.log('\n');
execSync('npx oh-my-logo "Svony" --block-font 3d --filled --palette-colors "#00ff88,#00ccff,#0088ff"', { stdio: 'inherit' });

// Studio underneath  
execSync('npx oh-my-logo "Studio" --block-font simple3d --filled --palette-colors "#ff6600,#ffcc00,#ffff00"', { stdio: 'inherit' });

console.log('\n');

// Tagline at bottom (smaller font)
execSync('npx oh-my-logo "Powered By Borg" -f small --palette-colors "#888888,#aaaaaa,#cccccc"', { stdio: 'inherit' });

console.log('\n');
