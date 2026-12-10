namespace BB
{
    /// The game's test switches, such as `-bb-pad`. Phones can't be given switches, so they also come from the BB_ARGS
    /// environment variable (the simulator passes on SIMCTL_CHILD_BB_ARGS).
    public static class Cli
    {
        public static readonly string[] Args = Read();
        public static bool Has(string s) => System.Array.Exists(Args, a => string.Equals(a, s, System.StringComparison.OrdinalIgnoreCase));

        // test runs keep going when the window is behind others (set before the first frame, or the player
        // never starts when launched from a terminal)
        [UnityEngine.RuntimeInitializeOnLoadMethod(UnityEngine.RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            UnityEngine.Debug.Log("[bb] args: " + string.Join(" ", Args));
            if (Has("-bb-bot") || Has("-bb-perf") || Has("-bb-tour") || Has("-bb-film")) UnityEngine.Application.runInBackground = true;
        }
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
