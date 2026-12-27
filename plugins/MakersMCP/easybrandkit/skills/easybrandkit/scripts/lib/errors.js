"use strict";

// A wrong argument, as the command line or the parameters give one. The
// command line exits with 2 for it, as it does for every wrong argument
// found before any work.

class ArgumentError extends Error {
  constructor(message) {
    super(message);
    this.name = "ArgumentError";
    this.exitCode = 2;
  }
}

// What a file is that is no regular file, in words: a named pipe, a
// socket or a device. null for a regular file or a folder.
function notFile(stat) {
  if (stat.isFile() || stat.isDirectory()) return null;
  return stat.isFIFO() ? "a named pipe" : stat.isSocket() ? "a socket" : stat.isCharacterDevice() || stat.isBlockDevice() ? "a device" : "no regular file";
}

module.exports = { ArgumentError, notFile };
