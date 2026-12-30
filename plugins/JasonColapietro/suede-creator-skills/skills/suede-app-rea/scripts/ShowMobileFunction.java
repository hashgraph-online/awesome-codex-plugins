// Print pseudocode for one named function or hexadecimal entry address.
//@category Mobile

import ghidra.app.decompiler.DecompInterface;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;

public class ShowMobileFunction extends GhidraScript {
    private Function findFunction(String selector) throws Exception {
        if (selector.startsWith("0x")) {
            return getFunctionAt(toAddr(selector.substring(2)));
        }
        Function match = null;
        for (var symbol : currentProgram.getSymbolTable().getSymbols(selector)) {
            monitor.checkCancelled();
            Function function = getFunctionAt(symbol.getAddress());
            if (function == null || !selector.equals(symbol.getName())) {
                continue;
            }
            if (match != null && !match.getEntryPoint().equals(function.getEntryPoint())) {
                throw new IllegalArgumentException("Multiple matches at " + match.getEntryPoint()
                    + " and " + function.getEntryPoint() + ". Select an entry using 0xADDRESS.");
            }
            match = function;
        }
        return match;
    }

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 1) {
            throw new IllegalArgumentException("Supply a function name or a hexadecimal entry address.");
        }
        Function function = findFunction(args[0]);
        if (function == null) {
            throw new IllegalArgumentException("No function at the supplied entry or name: " + args[0]);
        }
        DecompInterface decompiler = new DecompInterface();
        try {
            if (!decompiler.openProgram(currentProgram)) {
                throw new IllegalStateException(decompiler.getLastMessage());
            }
            var result = decompiler.decompileFunction(function, 60, monitor);
            if (!result.decompileCompleted() || result.getDecompiledFunction() == null) {
                throw new IllegalStateException("Decompilation incomplete: " + result.getErrorMessage());
            }
            println(function.getName(true) + " @ " + function.getEntryPoint());
            println(result.getDecompiledFunction().getC());
        } finally {
            decompiler.dispose();
        }
    }
}
