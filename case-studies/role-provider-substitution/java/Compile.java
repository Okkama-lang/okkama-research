import javax.tools.ToolProvider;

class Compile {
    public static void main(String[] arguments) {
        var compiler = ToolProvider.getSystemJavaCompiler();
        if (compiler == null) throw new IllegalStateException("JDK compiler unavailable");
        System.exit(compiler.run(System.in, System.out, System.err, arguments));
    }
}
