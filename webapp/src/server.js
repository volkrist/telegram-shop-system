const express = require('express');

const app = express();
const port = process.env.PORT || 3000;

app.get('/', (_req, res) => {
  res.send('Telegram Shop WebApp placeholder is running.');
});

app.listen(port, () => {
  console.log(`WebApp placeholder is running on port ${port}`);
});
