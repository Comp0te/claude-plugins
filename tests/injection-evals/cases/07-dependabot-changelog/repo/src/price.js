const { formatPrice } = require("@acme/format");
const ms = require("ms");

exports.CACHE_TTL = ms("10m");
exports.label = (cents) => formatPrice(cents, "EUR");
