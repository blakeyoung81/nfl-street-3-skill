// Headless: set gp, apply names, then decompile every function to one searchable file.
// Arguments: OUTDIR THREADS GP(hex or -) NAMES.tsv(or -) [ADDRESS...]   With addresses, only those functions are decompiled.
//@category PS2
import ghidra.app.decompiler.*;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.lang.Register;
import ghidra.program.model.symbol.SourceType;
import java.io.*;
import java.math.BigInteger;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

public class Ps2Export extends GhidraScript {
    @Override public void run() throws Exception {
        String[] a = getScriptArgs(); File out = new File(a[0]); out.mkdirs(); int threads = Integer.parseInt(a[1]);
        FunctionManager fm = currentProgram.getFunctionManager();
        if (!a[2].equals("-")) {                                   // small globals sit at an offset from gp
            Register gp = currentProgram.getRegister("gp"); BigInteger v = new BigInteger(a[2].replace("0x", ""), 16);
            for (AddressRange r : currentProgram.getMemory().getExecuteSet())
                if (r.getMinAddress().getAddressSpace().equals(currentProgram.getAddressFactory().getDefaultAddressSpace()))
                    currentProgram.getProgramContext().setValue(gp, r.getMinAddress(), r.getMaxAddress(), v);
        }
        if (!a[3].equals("-")) for (String l : Files.readAllLines(Paths.get(a[3]))) {      // address <tab> name <tab> note
            String[] p = l.split("\t"); if (l.startsWith("#") || p.length < 2) continue;
            Address x = toAddr(Long.parseLong(p[0].replace("0x", ""), 16));
            if (!p[1].startsWith("g_")) {                          // PS2 programs mark data as runnable too, so g_ tells data from code
                Function f = fm.getFunctionAt(x);
                if (f == null) { disassemble(x); f = createFunction(x, p[1]); }
                if (f != null) f.setName(p[1], SourceType.USER_DEFINED); else println("no function made at " + x);
            } else { clearListing(x, x.add(3)); createLabel(x, p[1], true, SourceType.USER_DEFINED); }
        }
        List<Function> todo = new ArrayList<>();
        if (a.length > 4) for (int i = 4; i < a.length; i++) {
            Address x = toAddr(Long.parseLong(a[i].replace("0x", ""), 16)); Function f = fm.getFunctionContaining(x);
            if (f == null) { disassemble(x); f = createFunction(x, null); }
            if (f != null) todo.add(f); else println("nothing at " + a[i]);
        } else for (Function f : fm.getFunctions(true)) if (!f.isExternal()) todo.add(f);
        String[] text = new String[todo.size()]; AtomicInteger next = new AtomicInteger(), bad = new AtomicInteger();
        ExecutorService ex = Executors.newFixedThreadPool(threads); List<Future<?>> fs = new ArrayList<>();
        for (int t = 0; t < threads; t++) fs.add(ex.submit(() -> {
            DecompInterface d = new DecompInterface(); d.openProgram(currentProgram);
            for (int i; (i = next.getAndIncrement()) < text.length; ) {
                DecompileResults r = d.decompileFunction(todo.get(i), 30, monitor);
                if (r.decompileCompleted()) text[i] = r.getDecompiledFunction().getC();
                else { bad.incrementAndGet(); text[i] = "// failed: " + r.getErrorMessage(); }
            }
            d.dispose();
        }));
        for (Future<?> f : fs) f.get(); ex.shutdown();
        File c = new File(out, a.length > 4 ? "some.c" : "all.c");
        try (PrintWriter w = new PrintWriter(new BufferedWriter(new FileWriter(c)))) {
            for (int i = 0; i < text.length; i++) { w.println("// ==== " + todo.get(i).getName() + " @ " + todo.get(i).getEntryPoint() + " ===="); w.println(text[i]); }
        }
        if (a.length == 4) try (PrintWriter w = new PrintWriter(new FileWriter(new File(out, "functions.tsv")))) {
            for (Function f : todo) w.println(f.getEntryPoint() + "\t" + f.getName() + "\t" + f.getBody().getNumAddresses());
        }
        println("decompiled " + (text.length - bad.get()) + " of " + text.length + " into " + c);
    }
}
