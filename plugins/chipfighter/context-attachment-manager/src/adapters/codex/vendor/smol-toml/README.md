# smol-toml

CAM ships the ES modules needed by `dist/parse.js` from [smol-toml 1.9.1](https://www.npmjs.com/package/smol-toml/v/1.9.1). The only change is trimming trailing whitespace. The parser runs locally and needs no package installation. See [LICENSE](LICENSE) for the BSD 3-Clause terms.

To refresh, verify the npm archive's integrity, copy the parser and its imported modules from `dist/` along with the package license, then run the Codex configuration tests. The archive for this version has integrity `sha512-j7WyPdf0CJoutMzMoPLF/bVXHtKZIT9Rb4eGeEbWw8X2t5oirjPgpL+OpaENZrILYaXqYwnVH+qgUwVbl+pUJQ==`.
