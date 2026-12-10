namespace BB
{
    /// The game's test switches, such as `-bb-pad`. Phones can't be given switches, so they also come from the BB_ARGS
    /// environment variable (the simulator passes on SIMCTL_CHILD_BB_ARGS).
    public static class Cli
    {
        public static readonly string[] Args = Read();
        static string[] Read()
        {
            var a = System.Environment.GetCommandLineArgs();
            var more = System.Environment.GetEnvironmentVariable("BB_ARGS");
            if (string.IsNullOrWhiteSpace(more)) return a;
            var all = new System.Collections.Generic.List<string>(a);
            all.AddRange(more.Split(' ', System.StringSplitOptions.RemoveEmptyEntries));
            return all.ToArray();
        }
    }
}
