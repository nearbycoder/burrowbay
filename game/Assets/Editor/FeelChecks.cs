using System.Collections;
using System.Collections.Generic;
using System.Linq;
using Unity.Collections;
using Unity.Jobs;
using Unity.Mathematics;
using UnityEngine;
using UnityEngine.UIElements;
using Random = UnityEngine.Random;

namespace BB.EditorTools
{
    /// The second half of PlayChecks: how digging, moving, buying and selling should behave, so a later change can't quietly
    /// undo it. Each one is something that used to go wrong, or that an upgrade promises.
    public static partial class PlayChecks
    {
        static Player P => Game.I.P;
        static State S => Game.S;
        static Ground Rock => Game.I.G;

        static void LetGo()
        {
            In.bFire = In.bAlt = In.bJump = In.bSprint = In.bCrouch = In.bInteract = false;
            In.bMove = In.bLook = Vector2.zero;
        }
        static IEnumerator Wait(float secs)
        {
            LetGo();
            for (float t = 0; t < secs; t += Time.captureDeltaTime) yield return null;
        }
        static void Wield(string head, int size)
        {
            if (!S.heads.Contains(head)) S.heads.Add(head);
            S.head = head;
            S.Set(S.headSize, head, size);
            Stats.Dirty();
        }
        static void Gear(string id, int level) { S.Set(S.gear, id, level); Stats.Dirty(); }
        static void Carve(Vector3 from, float r, Vector3 sweep = default) => Rock.Carve(from, r, 99, true, sweep: sweep);
        static void Click(VisualElement e)
        {
            using var c = ClickEvent.GetPooled();
            c.target = e;
            e.SendEvent(c);
        }

        static IEnumerator Feel()
        {
            Saves.Off = true;
            Time.captureDeltaTime = 1 / 60f;
            In.Bot = true;
            Game.I.God = true;
            S.tutorial = false;
            Talk.Stop();
            Upgrades();
            OldSave();
            Blocks();
            yield return Digging();
            yield return Moving();
            yield return Ashore();
            yield return Shards();
            yield return Seals();
            yield return Nails();
            yield return LiftComes();
            yield return Bounties();
            yield return Counter();
            yield return Rings();
            yield return Vein();
            yield return Arrow();
            yield return Apart();
            yield return Book();
            yield return Keeping();
            yield return Endings();
        }

        // ---------------------------------------------------------------- nothing is written over anything else
        static bool Seen(VisualElement e) { for (; e != null; e = e.parent) if (e.resolvedStyle.display == DisplayStyle.None || e.resolvedStyle.opacity < .1f) return false; return true; }
        static bool Touch(VisualElement a, VisualElement b) { var r = a.worldBound; return new Rect(r.x + 1, r.y + 1, r.width - 2, r.height - 2).Overlaps(b.worldBound); }

        /// The prompt, the marker that shows the way, what you just picked up, a find's card and the money that floats up out
        /// of it can all be up at once, close to the crosshair.
        static IEnumerator Apart()
        {
            var root = Ui.I.doc.rootVisualElement;
            var cam = Game.I.Cam.transform;
            VisualElement Prompt() => root.Q(null, "prompt").Q<Label>();
            List<VisualElement> Rows() => root.Query(className: "got").Where(e => e.ClassListContains("row") && Seen(e)).ToList();
            S.tutorial = true;
            S.pack.Clear(); S.pack.Add("ore_sea_glass");
            P.Place(new Vector3(0, Town.Deck + .1f, 29), 0);   // too far from Marge for the prompt to be hers
            yield return Wait(.5f);
            Talk.Stop(); Ui.Clean();
            var to = Town.Folk["marge"].transform.position + Vector3.up * 2.25f;
            string says = "Set the last sigil shard in its socket";
            var spot = Interact.Add(() => cam.position + cam.forward * 1.5f, 5, () => says, () => { });
            int both = 0, marks = 0, list = 0, way = 0, up = 0;
            for (int f = 0; f < 360; f++)
            {
                if (f % 30 == 0) { Ui.Picked("ore_sand_dollar"); Ui.Picked("ore_heartstone_shard"); Ui.Picked("ore_coal"); }
                var v = to - cam.position;
                P.yaw = Mathf.Atan2(v.x, v.z) * Mathf.Rad2Deg + 26 * Mathf.Sin(f * .11f);
                P.pitch = 10 + 34 * Mathf.Sin(f * .023f);
                yield return null;
                up = Seen(Prompt()) ? up + 1 : 0;
                if (up < 4) continue;   // it fades in over a frame or two
                var rows = Rows();
                var mark = root.Q(null, "waypoint");
                bool marked = Seen(mark) && mark.resolvedStyle.opacity > .6f;
                if (rows.Count > 0) both++;
                if (marked) marks++;
                if (rows.Exists(r => Touch(Prompt(), r))) list++;
                if (marked && (Touch(mark, Prompt()) || rows.Exists(r => Touch(mark, r)))) { way++; if (way < 6) Debug.Log($"[check] marker {mark.worldBound} prompt {Prompt().worldBound} rows {string.Join(" ", rows.Select(r => r.worldBound.ToString()))}"); }
            }
            Interact.Remove(spot);
            Expect(both > 200 && marks > 60 && list == 0 && way == 0, $"a prompt, the marker and what you just picked up keep clear of each other (list {list} of {both}, marker {way} of {marks})");

            // when the words change the list is out of the way in that very frame, not the next one
            spot = Interact.Add(() => cam.position + cam.forward * 1.5f, 5, () => says, () => { });
            IEnumerator Says(string words, bool finding)   // the prompt's words are looked at ten times a second, on the clock: keep finding things till then
            {
                says = words;
                float until = Time.realtimeSinceStartup + 3;
                for (int n = 0; Time.realtimeSinceStartup < until && !((Label)Prompt()).text.EndsWith(words); n++)
                {
                    if (finding && n % 40 == 0) { Ui.Picked("ore_sand_dollar"); Ui.Picked("ore_heartstone_shard"); Ui.Picked("ore_coal"); }
                    yield return null;
                }
            }
            int longer = 0, under = 0;
            for (int k = 0; k < 4; k++)
            {
                Ui.Clean();
                yield return Says("Sit", false);
                yield return Frames(3);
                yield return Says("Set the last sigil shard in its socket", true);
                for (int f = 0; f < 10; f++)   // starting with the first frame they're on the screen
                {
                    if (Prompt().worldBound.width > 300 && Rows().Count > 0) { longer++; if (Rows().Exists(r => Touch(Prompt(), r))) under++; }
                    yield return null;
                }
            }
            Interact.Remove(spot);
            Expect(longer > 30 && under == 0, $"a prompt that gets longer moves the list in the same frame ({under} of {longer} late)");

            S.tutorial = false;
            S.pack.Clear();
            Ui.Clean();
            yield return Wait(.2f);
            P.pitch = 0;
            Ui.Discover("Anchor pin", "4 of 4 pulled", "That's the last of them. Go down to the Heartpearl: she's awake.\nJuni pays $1.20M for the iron.", "anchor_pin", Color.white);
            var card = root.Q(null, "cardbox");
            for (float until = Time.realtimeSinceStartup + 4; Time.realtimeSinceStartup < until && !Seen(card);) yield return null;
            int floats = 0, covered = 0;
            for (int f = 0; f < 210 && Seen(card); f++)
            {
                if (f % 35 == 0) Ui.Pop(cam.position + cam.forward * 3 + cam.up * (f / 35 * .32f - .5f) + cam.right * (f / 35 % 2 * .5f - .1f), "+$1.20M", Color.yellow);
                if (f % 30 == 0) { Ui.Picked("ore_sand_dollar"); Ui.Picked("ore_heartstone_shard"); }
                yield return null;
                var money = root.Query(className: "popl").Where(Seen).ToList();
                floats += money.Count;
                foreach (var p in money) if (Touch(p, card) || Rows().Exists(r => Touch(p, r)) || money.Exists(o => o != p && Touch(p, o))) covered++;
            }
            Expect(floats > 150 && covered == 0, $"money floating up keeps off a find's card, the list and the rest of the money ({covered} of {floats})");

            // the last seal goes while one of its shards still rings
            var open = S.gatesOpen.ToList();
            S.gatesOpen.Clear(); S.gatesOpen.AddRange(new[] { 1, 2, 3 });
            var shard = (Vector3)Finds.I.Specials.First(n => n.kind == Kind.Shard && n.key[1] == '4' && !S.Taken(n.id)).p;
            var by = shard + new Vector3(-shard.x, 0, -shard.z).normalized * 4;
            Carve(by + Vector3.up, 2.2f);
            P.Place(by, 0);
            int threw = 0;
            void Count(string m, string t, LogType type) { if (type == LogType.Exception) threw++; }
            for (int i = 0; i < 90 && !(Ui.HearsShard && !Talk.I.Busy); i++) { Talk.Stop(); yield return null; }
            bool heard = Ui.HearsShard;
            Application.logMessageReceived += Count;
            S.gatesOpen.Add(4);
            for (int i = 0; i < 3; i++) { Talk.Stop(); yield return null; }
            Application.logMessageReceived -= Count;
            S.gatesOpen.Clear(); S.gatesOpen.AddRange(open);
            Expect(heard && threw == 0, "opening the last seal with a shard still on the radar leaves the story running");
            Talk.Stop(); Ui.Clean();
            yield return Wait(.2f);
        }

        // ---------------------------------------------------------------- saving
        /// What a save has to bring back: the shape of every dug chunk, and the finds still in it.
        static Dictionary<int3, string> Dug()
        {
            var all = new Dictionary<int3, string>();
            foreach (var k in Rock.All.Where(c => c.Edited).Select(c => c.Key).ToList())
            {
                var ch = Rock.Get(k);
                uint h = 2166136261;
                foreach (sbyte d in ch.D) h = (h ^ (byte)d) * 16777619;
                all[k] = h + " " + string.Join(" ", ch.Nodes.Select(n => n.id + n.key + n.p + n.scale).OrderBy(x => x));
            }
            return all;
        }
        static bool Same(Dictionary<int3, string> a, Dictionary<int3, string> b) => a.Count == b.Count && a.All(x => b.TryGetValue(x.Key, out var y) && x.Value == y);

        static IEnumerator Keeping()
        {
            Saves.Off = false;
            string at = System.IO.Path.Combine(Saves.Dir, Saves.Slot), rows = at + ".rows", old = at + ".ground";
            var g = Game.I;
            g.Begin(true);
            yield return Frames(5);
            // a few shafts at different depths, picking up some of what was in the way and leaving the rest in the walls
            foreach (float d in new[] { 4f, 140, 377, 820 })
            for (int i = 0; i < 24; i++)
            {
                var c = new Vector3(6 * Mathf.Sin(i * 1.7f), -d - i * .8f, 6 * Mathf.Cos(i * 2.3f));
                Carve(c, 1.5f);
                g.F.Hit(c, 1.5f);
            }
            g.SaveNow();
            var was = Dug();
            int files = System.IO.Directory.GetFiles(rows).Length;
            Expect(was.Count > 60 && files > 15 && files == was.Keys.Select(k => k.y).Distinct().Count() && was.Values.Any(x => x.Contains("_") || x.Split(' ').Length > 2),
                   "a save writes one file for every row of dug ground");
            g.Begin(false);
            Expect(Same(was, Dug()), "loading brings back the same holes with the same finds still in their walls");
            yield return Frames(3);

            // only what changed gets written
            g.SaveNow();
            var times = System.IO.Directory.GetFiles(rows).ToDictionary(f => f, f => System.IO.File.GetLastWriteTimeUtc(f).Ticks);
            yield return new WaitForSecondsRealtime(.05f);
            Carve(new Vector3(3, -380, 3), 1.2f);
            g.SaveNow();
            int fresh = System.IO.Directory.GetFiles(rows).Count(f => !times.TryGetValue(f, out long t) || System.IO.File.GetLastWriteTimeUtc(f).Ticks != t);
            Expect(fresh > 0 && fresh < 3, "an autosave only writes the rows that were dug");

            // the same a step a frame, as a browser has to
            Saves.Threads = false;
            Carve(new Vector3(-3, -150, 3), 2);
            times = System.IO.Directory.GetFiles(rows).ToDictionary(f => f, f => System.IO.File.GetLastWriteTimeUtc(f).Ticks);
            g.Save();
            bool waits = System.IO.Directory.GetFiles(rows).All(f => times.TryGetValue(f, out long t) && System.IO.File.GetLastWriteTimeUtc(f).Ticks == t);
            yield return Frames(60);
            fresh = System.IO.Directory.GetFiles(rows).Count(f => !times.TryGetValue(f, out long t) || System.IO.File.GetLastWriteTimeUtc(f).Ticks != t);
            was = Dug();
            g.Begin(false);
            Expect(waits && fresh > 0 && fresh < 4 && Same(was, Dug()), "saving without threads does a little each frame, and keeps everything too");
            Saves.Threads = true;

            // a save from before, with all of the ground in one file
            var one = new List<byte>(System.BitConverter.GetBytes(1));
            one.AddRange(System.BitConverter.GetBytes(was.Count));
            foreach (var (_, raw) in Rock.Save(true)) one.AddRange(raw.Skip(8));
            Saves.Settle();
            System.IO.Directory.Delete(rows, true);
            using (var z = new System.IO.Compression.DeflateStream(System.IO.File.Create(old), System.IO.Compression.CompressionLevel.Fastest)) z.Write(one.ToArray(), 0, one.Count);
            g.Begin(false);
            bool same = Same(was, Dug());
            Saves.Settle();
            Expect(same && System.IO.Directory.GetFiles(rows).Length == was.Keys.Select(k => k.y).Distinct().Count() && !System.IO.File.Exists(old) && System.IO.File.Exists(old + ".old"),
                   "a save from an older version loads, and is kept beside the new one");
            g.Begin(false);
            Expect(Same(was, Dug()), "and nothing is lost in between");

            // the anchor pins
            foreach (int i in new[] { 0, 1, 3 }) S.Take(Pins.Id(i));
            g.SaveNow();
            g.Begin(false);
            bool last = Pins.Pulled == 3 && !Pins.Out && Pins.I.transform.childCount == 1;
            S.seen.Add("ch.heart");
            g.SaveNow();
            g.Begin(false);
            Expect(last && Pins.Out && Pins.I.transform.childCount == 0, "pulled pins stay gone, and a save that had met the Heartpearl before there were any counts as free");

            // the computer went off just as a save was being put in place
            Saves.Settle();
            var row = System.IO.Directory.GetFiles(rows).OrderBy(x => x).Last();
            foreach (var f in new[] { at + ".json", row }) System.IO.File.Move(f, f + ".tmp");
            bool there = Saves.Exists;
            g.Begin(false);
            Expect(there && Same(was, Dug()) && System.IO.File.Exists(at + ".json") && System.IO.File.Exists(row), "a save cut off halfway through being written is still there");

            // one bad file costs the holes in it, nothing else
            Saves.Settle();
            string bad = System.IO.Directory.GetFiles(rows).OrderBy(x => x).First();
            int y = int.Parse(System.IO.Path.GetFileNameWithoutExtension(bad));
            System.IO.File.WriteAllBytes(bad, new byte[] { 1, 2, 3 });
            g.Begin(false);
            var left = Dug();
            Expect(g.Playing && left.Count > 0 && left.Count == was.Keys.Count(k => k.y != y), "a damaged file only costs the holes in it");

            Saves.Wipe();
            Expect(!Saves.Exists && System.IO.Directory.GetFileSystemEntries(Saves.Dir, Saves.Slot + "*").Length == 0, "starting over leaves nothing behind");
            Saves.Off = true;
        }

        // ---------------------------------------------------------------- the endings, and starting over
        static IEnumerator Endings()
        {
            Saves.Off = false;
            var g = Game.I;
            var root = Ui.I.doc.rootVisualElement;
            VisualElement Button(string text) => root.Query(className: "btn").ToList().FirstOrDefault(b => b.Q<Label>()?.text.Contains(text) == true);
            // a scene played line by line until something comes of it
            IEnumerator Hear(System.Func<bool> until)
            {
                LetGo();
                for (int i = 0; i < 600 && !until(); i++) { if (i % 4 == 3) Talk.Skip(); yield return null; }
            }
            IEnumerator Press(string text)
            {
                var b = Button(text);
                if (b != null) Click(b); else Debug.Log($"[check] there's no \"{text}\" to press");
                yield return Frames(3);
            }
            IEnumerator Home() { for (float t = Time.realtimeSinceStartup; Time.realtimeSinceStartup - t < 8 && P.Depth > 1;) yield return null; yield return Frames(5); }
            IEnumerator Touch()
            {
                P.Place(new Vector3(0, -985.4f, -3.2f), 0);
                yield return Wait(.5f);
                bool there = Interact.Current?.Label() == "Touch the Heartpearl";
                if (!there) Debug.Log($"[check] at {P.transform.position} the thing to use is {Interact.Current?.Label() ?? "nothing"}");
                In.bInteract = true;
                yield return Frames(4);
            }
            g.Begin(true);
            yield return Frames(5);
            Talk.Stop();
            S.tutorial = false;
            S.maxDepth = 980;
            S.money = 100;
            for (int n = 1; n <= 4; n++) S.gatesOpen.Add(n);
            for (int i = 0; i < Pins.Count; i++) S.Take(Pins.Id(i));
            Gates.Sync(); Pins.Sync();
            Wield("quake", 1);

            P.Place(new Vector3(5, -984.9f, 5), 225);
            yield return Hear(() => Button("Take it") != null);
            bool asks = Button("Take it") != null && Button("Wake her") == null && Button("Crown her") == null;
            yield return Press("Not yet");
            yield return Home();
            Expect(asks && P.Depth < 1 && !Ui.Open && Time.timeScale == 1, "the Heartpearl asks what you'll do, offers only what you've earned, and takes not yet for an answer");

            yield return Touch();
            double before = S.money;
            yield return Press("Take it");
            yield return Hear(() => Button("Back") != null);
            bool rich = S.money - before == 25_000_000 && S.endings.Contains("take");
            yield return Press("Back");
            yield return Home();
            Expect(rich && P.Depth < 1 && !Ui.Open && g.Playing && Time.timeScale == 1, "take the Heartpearl: rich, credits, and back to your hole");

            for (int i = 1; i <= 12; i++) S.journal.Add("journal_" + i);
            foreach (var r in Content.Relics.Where(r => r.set == "heart")) S.donated.Add(r.id);
            S.commissionsDone.Add("seacrown");
            Stats.Dirty();
            bool both = true;
            foreach (var (pick, id) in new[] { ("Wake her", "wake"), ("Crown her", "crown") })
            {
                yield return Touch();
                yield return Press(pick);
                yield return Hear(() => Button("Back") != null);
                both &= S.endings.Contains(id);
                yield return Press("Back");
                yield return Home();
                both &= P.Depth < 1 && !Ui.Open && Time.timeScale == 1;
            }
            Expect(both && S.endings.Count == 3, "Nana's way and the Sea Crown end it too, once you've earned them");

            // and a New Tide, from the Mayor's counter
            Carve(new Vector3(3, -2, 3), 2);
            S.level = 30;
            int pearls = Story.PearlsNow;
            uint seed = S.seed;
            Ui.Show("mayor");
            yield return Frames(4);
            Talk.Stop();
            yield return Press("Begin a New Tide");
            yield return Press("Begin the Tide");
            yield return Frames(10);
            bool New() => S.tide == 1 && pearls > 0 && S.pearls == pearls && S.level == 30 && S.seed != seed && S.endings.Count == 3 && S.money < 1 && S.heads.Count == 1 && S.maxDepth < 1 && !S.tutorial
                          && S.gatesOpen.Count == 0 && !Pins.Out && Pins.I.transform.childCount == Pins.Count && Rock.Solid(new Vector3(3, -2, 3)) && P.Depth < 1 && g.Playing;
            bool fresh = New() && !Ui.Open && Time.timeScale == 1;
            Talk.Stop();
            g.SaveNow();
            g.Begin(false);
            yield return Frames(5);
            Expect(fresh && New(), "a New Tide starts a fresh island, seals and pins and all, and keeps what you've learned");
            Talk.Stop();
            Saves.Wipe();
            Saves.Off = true;
        }

        // ---------------------------------------------------------------- upgrades are always worth it
        static void Upgrades()
        {
            var stat = new Dictionary<string, System.Func<float>>
            {
                ["motor"] = () => Stats.DigRate(10, 1), ["pack"] = () => Stats.Pack, ["boots"] = () => Stats.Jump, ["jetpack"] = () => Stats.Fuel,
                ["lantern"] = () => Stats.Light, ["radar"] = () => Stats.Radar, ["hull"] = () => Stats.Hp(10), ["magnet"] = () => Stats.Magnet, ["coolant"] = () => Stats.HeatMax,
            };
            S.money = 1e12;
            foreach (var g in Content.Gear)
            {
                bool better = g.five != null && g.ten != null, dearer = true;
                for (int lv = S.Gear(g.id); lv < 10; lv++)
                {
                    float was = stat[g.id](), cost = Game.I.GearCost(g);
                    double money = S.money;
                    better &= Game.I.BuyGear(g) && S.Gear(g.id) == lv + 1 && stat[g.id]() > was;
                    dearer &= System.Math.Abs(money - S.money - cost) < 1 && (lv == 9 || Game.I.GearCost(g) > cost);
                }
                Expect(better && dearer && !Game.I.BuyGear(g), $"every level of {g.name} does more than the last, and costs what it says");
                Gear(g.id, 0);
            }
            bool wider = true;
            float widest = 0, price = -1;
            foreach (var h in Content.Heads)
            {
                wider &= h.price > price && (h.price <= 0 || Game.I.BuyHead(h));
                price = h.price;
                for (int size = 1; size <= Content.MaxSize; size++)
                {
                    if (size > 1) wider &= Game.I.LevelHead(h);
                    wider &= S.head == h.id && Stats.DigRadius > widest;
                    widest = Stats.DigRadius;
                }
            }
            Expect(wider && Stats.Mastered == Content.Heads.Length, "every head and size digs wider than anything before it");
            // A suggestion you can't act on would leave the goal box stuck.
            S.money = 0; S.maxDepth = 900;
            Expect(Goal.Current(Goal.All()) != null && Goal.All().All(g => g.cost > 0), "there is always something to save for");
            // Stuck above rock you can't cut, with a pack cheap enough to pay for itself first.
            S.heads.RemoveAll(h => h != "trowel" && h != "spade");
            S.head = "spade"; S.maxDepth = 178; S.goal = "";
            Gear("pack", 3);
            var said = new HashSet<string>();
            for (int i = 0; i < 20; i++) { S.money = i / 20.0 * Game.I.GearCost(Content.GearOf("pack")); said.Add(Goal.Current(Goal.All()).id); }
            S.money = Content.HeadOf("pick").price * .95;
            string then = Goal.Current(Goal.All()).id;
            Expect(said.Count == 1 && said.Contains("gear_pack") && then == "head_pick", $"the goal is a pack that pays for itself, then the head you need ({string.Join(", ", said)}, {then})");
            Gear("pack", 0);
            S.maxDepth = 40;
            S.heads.RemoveAll(h => h != "trowel");
            S.headSize.Clear();
            S.head = "trowel";
            Stats.Dirty();
        }

        // ---------------------------------------------------------------- ground nobody has to work out
        static void Blocks()
        {
            using var caverns = new NativeArray<float4>(Game.Caverns(S.seed), Allocator.TempJob);
            using var gates = new NativeArray<float>(Content.Gates, Allocator.TempJob);
            using var made = new NativeArray<sbyte>(Vox.N * Vox.N * Vox.N, Allocator.TempJob);
            int sure = 0, wrong = 0;
            for (int n = 0; n < 500; n++)
            {
                var k = new int3(Random.Range(Vox.MinCx - 1, Vox.MaxCx + 2), Random.Range(Vox.MinCy, Vox.MaxCy + 2), Random.Range(Vox.MinCx - 1, Vox.MaxCx + 2));
                sbyte all = Ground.I.Sure(k);
                if (all == 0) continue;
                sure++;
                new GenJob { Key = k, Seed = S.seed, Caverns = caverns, Gates = gates, Out = made }.Run();
                foreach (sbyte d in made) if (d != all * 127) { wrong++; break; }
            }
            Expect(sure > 200 && wrong == 0, $"ground that's sure to be solid or empty really is ({sure} blocks, {wrong} wrong)");
        }

        // ---------------------------------------------------------------- a save from before the Motor
        static void OldSave()
        {
            var old = JsonUtility.FromJson<State>("{\"version\":1,\"money\":1234,\"heads\":[\"trowel\",\"spade\"],\"head\":\"spade\",\"headSize\":[{\"k\":\"trowel\",\"v\":10},{\"k\":\"spade\",\"v\":6}],\"headSpeed\":[{\"k\":\"spade\",\"v\":8}],\"gear\":[{\"k\":\"pack\",\"v\":3}]}");
            old.Upgrade();
            float bite = Content.HeadOf("spade").Radius(old.HeadSize("spade")), rate = Content.GearOf("motor").values[old.Gear("motor")];
            Expect(old.version == 2 && old.money == 1234 && old.Gear("pack") == 3 && bite >= 1.12f && rate >= 5.4f, "an old save keeps its money, and digs at least as wide and fast");
        }

        // ---------------------------------------------------------------- digging
        static IEnumerator Digging()
        {
            // Looking at the sand by your toes has to take you down, with every head, big or small.
            bool sinks = true;
            int i = 0;
            foreach (var h in Content.Heads)
                foreach (int size in new[] { 1, 5 })
                {
                    Wield(h.id, size);
                    Gear("motor", 2);
                    P.Place(new Vector3(-10 + i % 4 * 6, 1.2f, -10 + i / 4 * 7), 0);
                    i++;
                    yield return Wait(.8f);
                    float from = P.Depth;
                    P.pitch = 66;
                    In.bFire = true;
                    for (int f = 0; f < 120; f++) yield return null;
                    if (P.Depth < from + 1.2f) { sinks = false; Debug.Log($"[check] {h.id} size {size} only sank {P.Depth - from:0.0} m"); }
                    // and then out again: hold jump against the wall
                    yield return Wait(.5f);
                    P.pitch = 0;
                    In.bJump = true;
                    In.bMove = Vector2.up;
                    int up = 0, stall = 0;
                    float deep = P.Depth, best = deep;
                    for (; up < 1800 && P.Depth > .05f; up++)
                    {
                        // a person who stops rising lets go, turns a little and tries again
                        if (++stall > 72) { stall = 0; In.bJump = false; P.yaw += 35; yield return null; In.bJump = true; }
                        yield return null;
                        if (P.Depth < best - .05f) { best = P.Depth; stall = 0; }
                    }
                    float speed = deep / (up * Time.captureDeltaTime);
                    if (P.Depth > .05f || speed < 1.3f) { sinks = false; Debug.Log($"[check] {h.id} size {size}: out of {deep:0.0} m at {speed:0.0} m/s, now at {P.Depth:0.0} m"); }
                }
            Expect(sinks, "digging at your feet sinks you, and you can always climb back out");

            // A tunnel dug at eye level with the smallest head is one you can walk into.
            Wield("trowel", 1);
            P.Place(new Vector3(11, -20, -12), 0);
            Carve(new Vector3(11, -19.2f, -12), 1.2f);
            P.Place(new Vector3(11, -20, -12), 0);
            yield return Wait(1);
            float z = P.transform.position.z;
            P.pitch = 5;
            In.bFire = true;
            In.bMove = Vector2.up;
            for (int f = 0; f < 420; f++) yield return null;
            Expect(P.transform.position.z > z + 3, "digging straight ahead makes a tunnel you can walk along");
            yield return Wait(.2f);
        }

        // ---------------------------------------------------------------- moving
        static IEnumerator Moving()
        {
            // a passage lower than you are tall
            Carve(new Vector3(-11, -29.2f, -10), 1.3f);
            for (float z = -10; z < -2; z += .4f) Carve(new Vector3(-11, -29.75f, z), .74f);
            Carve(new Vector3(-11, -29.2f, -1), 1.3f);
            P.Place(new Vector3(-11, -30.3f, -10), 0);
            yield return Wait(1);
            float low = 9;
            In.bMove = Vector2.up;
            for (int f = 0; f < 240 && P.transform.position.z < -2.2f; f++) { yield return null; low = Mathf.Min(low, P.cc.height); }
            Expect(P.transform.position.z >= -2.2f && low < 1.6f, "you duck by yourself to fit a low passage");
            yield return Wait(.5f);

            // the jetpack: off the floor of a deep shaft
            var bottom = new Vector3(11, -90, 11);
            for (float y = 0; y < 60; y += 1) Carve(bottom + Vector3.up * (y + 1.6f), 1.9f);
            float Climb(float from) => from - P.Depth;
            float slow = 0;
            foreach (int level in new[] { 1, 10 })
            {
                Gear("jetpack", level);
                P.Place(bottom, 0);
                yield return Wait(1);
                P.fuel = Stats.Fuel;
                float from = P.Depth, t = 0, full = Stats.Fuel;
                In.bJump = true;
                while (t < full + .6f && P.Depth > 34) { t += Time.captureDeltaTime; yield return null; }
                float speed = Climb(from) / t;
                if (level == 1) { slow = speed; Expect(speed > 4.5f, "the first jetpack lifts you quickly"); }
                else Expect(speed > slow * 1.35f, "the last jetpack climbs much faster");
            }
            Gear("jetpack", 0);

            // a long fall hurts, but never takes you from healthy to out
            Game.I.God = false;
            Gear("hull", 0);
            P.Place(bottom + Vector3.up * 58, 0);
            P.hp = Stats.Hp(P.Depth);
            int outs = S.blackouts;
            LetGo();
            for (int f = 0; f < 300 && !P.grounded; f++) yield return null;
            Expect(P.grounded && P.hp > 0 && P.hp < Stats.Hp(P.Depth) * .8f && S.blackouts == outs, "a sixty metre fall hurts but leaves you standing");
            Game.I.God = true;
            P.hp = Stats.Hp(0);
            yield return Wait(.3f);
        }

        // ---------------------------------------------------------------- the town, the pier and the sea
        static IEnumerator Ashore()
        {
            IEnumerator Walk(System.Func<Vector3> to, System.Func<bool> there, float secs)
            {
                In.bSprint = true;
                for (float t = 0; t < secs && !there(); t += Time.captureDeltaTime)
                {
                    Talk.Stop();
                    if (Ui.Open) Ui.Close();
                    var d = to() - P.transform.position;
                    P.yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
                    In.bMove = Vector2.up;
                    yield return null;
                }
                LetGo();
            }
            string missed = "";
            foreach (string who in new[] { "marge", "dex", "pike", "mayor", "juni" })
            {
                Vector3 Them() => Town.Folk[who].transform.position;
                bool Met() => Interact.Current != null && Vector3.Distance(Interact.Current.At(), Them() + Vector3.up * 1.2f) < .1f;
                // the flower bed in the middle of the square stands between the stairs and the Mayor
                P.Place(who == "mayor" ? new Vector3(4.5f, Town.Deck + .05f, 36) : new Vector3(0, Town.Deck + .05f, 24.5f), 0);
                yield return Wait(.3f);
                yield return Walk(Them, Met, 6);
                if (!Met()) missed += " " + who;
            }
            Expect(missed == "", "nothing stands between the stairs and the counters" + missed);

            P.Place(new Vector3(32, .3f, -18), 180);
            yield return Wait(.3f);
            yield return Walk(() => new Vector3(32, 0, -90), () => P.transform.position.z < -60, 12);
            Expect(P.transform.position.z < -60 && P.transform.position.y > 0, "the pier can be walked to its end");

            float deepest = 0, far = 0;
            P.Place(new Vector3(-10, .1f, -20), 180);
            yield return Wait(.3f);
            yield return Walk(() => new Vector3(-10, 0, -200), () => (deepest = Mathf.Max(deepest, P.Depth)) > 0 || P.transform.position.y < -1.65f, 12);
            far = P.transform.position.z;
            // the fade runs on the clock, not on the game's time
            for (float until = Time.realtimeSinceStartup + 3; Time.realtimeSinceStartup < until && P.transform.position.z < far + 3;) { deepest = Mathf.Max(deepest, P.Depth); yield return null; }
            Expect(far < -24 && P.transform.position.z > -24 && P.transform.position.y > -1.6f && deepest == 0, "wade too far out and the tide brings you back, and none of it counts as digging");
            yield return Wait(1);
        }

        // ---------------------------------------------------------------- the seals' shards
        /// There's so much ore that shards were never among the radar's nearest things, and nothing else said where they were.
        static IEnumerator Shards()
        {
            var list = new List<Node>();
            var open = S.gatesOpen.ToList();
            int passed = 0, tuned = 0, buried = 0, all = 0;
            Gear("radar", 3);
            for (int n = 1; n <= 4; n++)
            {
                foreach (var s in Finds.I.Specials.Where(q => q.kind == Kind.Shard && q.key[1] - '0' == n))
                {
                    list.Clear();
                    Finds.I.Placed(new float3(0, s.p.y, 0), Stats.Radar, false, false, 6, list);
                    if (list.Contains(s)) passed++;
                }
                S.seen.Add("ch.gate." + n);
                list.Clear();
                Finds.I.Placed(new float3(12, 1 - Content.Gates[n - 1], 12), Stats.Radar, false, false, 6, list);
                tuned += list.Count(q => q.kind == Kind.Shard);
                S.gatesOpen.Add(n);
            }
            S.gatesOpen.Clear(); S.gatesOpen.AddRange(open);
            for (int n = 1; n <= 4; n++) S.seen.Remove("ch.gate." + n);
            Expect(passed == 12 && tuned == 12, "the radar hears every shard from the middle of the lot, and from anywhere once you've stood on its seal");
            foreach (var f in Finds.I.Specials.Where(q => q.kind is Kind.Relic or Kind.Journal or Kind.Chest or Kind.Bank && !S.Taken(q.id)))
            {
                all++;
                list.Clear();
                Finds.I.Placed(f.p + new float3(0, 7, 0), 8, true, true, 6, list);
                if (list.Contains(f)) buried++;
            }
            Expect(buried == all, "with the knacks for it, the radar hears every relic, page, chest and bank however much ore is around it");

            S.maxDepth = Mathf.Max(S.maxDepth, 150);
            var at = new Vector3(5, -Content.Gates[0] + 1.2f, 3);
            Carve(at + Vector3.up * 1.4f, 2.2f);
            P.Place(at, 0);
            yield return Wait(2);
            for (int i = 0; i < 60 && Talk.I.Busy; i++) { Talk.Skip(); yield return Frames(2); }
            var root = Ui.I.doc.rootVisualElement;
            int Marks() => root.Query(className: "shard").ToList().Count(b => b.ClassListContains("blip") && b.resolvedStyle.display != DisplayStyle.None && b.Q<Label>().text.EndsWith(" m"));
            int Lit() => root.Query(className: "got").ToList().Count(b => b.ClassListContains("icon") && b.resolvedStyle.display != DisplayStyle.None);
            yield return Frames(40);
            bool three = Marks() == 3 && Lit() == 0;
            var first = Finds.I.Specials.First(q => q.kind == Kind.Shard && q.key == "g1_1");
            Game.I.Dug(Rock.Carve(first.p, 1.2f, 99, true), (Vector3)first.p, 1.2f);
            for (float until = Time.realtimeSinceStartup + 3; Time.realtimeSinceStartup < until && (Marks() != 2 || Lit() != 1);) yield return null;   // markers fade on the clock
            if (!three || Marks() != 2 || Lit() != 1) Debug.Log($"[check] markers: three {three}, then {Marks()}, lit {Lit()}");
            Expect(three && Marks() == 2 && Lit() == 1 && Gates.Found(1) == 1, "standing on a seal, each missing shard has a marker with its distance, and finding one lights it up");
            Ui.Close();
            Talk.Stop();
            yield return Wait(.5f);
        }

        // ---------------------------------------------------------------- the seals
        static IEnumerator Seals()
        {
            bool through = true;
            for (int n = 1; n <= 4; n++)
            {
                float gate = Content.Gates[n - 1];
                for (int k = 0; k < 3; k++) if (!S.shards.Contains($"g{n}_{k}")) S.shards.Add($"g{n}_{k}");
                Wield(Content.Heads[n + 1].id, 2);
                Gear("motor", n * 2);
                var at = new Vector3(n % 2 == 0 ? -9 : 8, -gate + 4, n < 3 ? 7 : -8);
                Carve(at + Vector3.up, 1.6f);
                P.Place(at, 0);
                yield return Wait(1);
                P.pitch = 88;
                In.bFire = true;
                for (int f = 0; f < 240; f++) yield return null;
                bool shut = P.Depth < gate + 1;   // a closed seal holds
                yield return Wait(.2f);
                Gates.Offer(n);
                yield return Wait(3.6f);
                // then straight for the middle, digging, the way anyone would
                In.bFire = true;
                float still = 0;
                var was = P.transform.position;
                for (int f = 0; f < 1200 && P.Depth < gate + 3; f++)
                {
                    var p = P.transform.position;
                    if (new Vector2(p.x, p.z).magnitude > 1.5f) { P.yaw = Mathf.Atan2(-p.x, -p.z) * Mathf.Rad2Deg; P.pitch = 18; In.bMove = Vector2.up; }
                    else { P.pitch = 88; In.bMove = Vector2.zero; }
                    In.bJump = still > .6f && still % .6f < .3f;
                    yield return null;
                    if ((P.transform.position - was).magnitude > .25f) { was = P.transform.position; still = 0; } else still += Time.captureDeltaTime;
                }
                if (!shut || P.Depth < gate + 3) { through = false; Debug.Log($"[check] seal {n}: held {shut}, then stopped at {P.Depth - gate:+0.0;-0.0} m"); }
                yield return Wait(.1f);
            }
            Expect(through, "each seal holds until its shards are set, then lets you through");
        }

        // ---------------------------------------------------------------- the anchor pins
        static IEnumerator Nails()
        {
            Wield("quake", 1);
            Gear("pack", 10);
            var pins = Finds.I.Specials.Where(n => n.kind == Kind.Pin).ToList();
            // each stands in solid rock you can dig, clear of the seal above and the Heartpearl's dome below
            bool stand = pins.Count == Pins.Count;
            foreach (var n in pins)
                for (float y = -5; y <= 6; y += .5f)
                    for (int a = 0; a < 8; a++)
                    {
                        var q = n.p + new float3(Mathf.Sin(a * .785f) * 2, y, Mathf.Cos(a * .785f) * 2);
                        if (Mathf.Abs(q.x) > Vox.Half - 1.5f || Mathf.Abs(q.z) > Vox.Half - 1.5f || -q.y < Content.Gates[3] + 2 || -q.y > 968 || Rock.Base(q, S.seed) <= 0) stand = false;
                    }
            Expect(stand, "four anchor pins stand in solid Heartstone, where the Quake Bore can dig all round them");

            var chamber = new Vector3(5, -984.9f, 5);
            P.Place(chamber, 225);
            yield return Wait(.4f);
            bool dim = !Story.Finale;
            double before = S.money;
            int pulled = 0;
            foreach (var n in pins)
            {
                P.Place((Vector3)n.p + new Vector3(0, 7, 0), 0);
                for (float y = 6.5f; y > -5; y -= 1.2f) Rock.Carve(n.p + new float3(0, y, 0), 2.6f, Stats.Tier);
                yield return Wait(.5f);
                if (S.Taken(n.id) && Pins.Pulled == ++pulled && System.Math.Abs(S.money - before - Pins.Pay * pulled) < 1) continue;
                Debug.Log($"[check] {n.key}: {Pins.Loose(n):0.00} loose, taken {S.Taken(n.id)}, {Pins.Pulled} pulled, paid {S.money - before:0}");
                pulled = -9;
            }
            yield return Wait(4);
            Expect(dim && pulled == 4, "dig the rock from round a pin and it goes, and pays, once");
            P.Place(chamber, 225);
            yield return Wait(.4f);
            Expect(Pins.Out && Story.Finale, "the Heartpearl only wakes when all four are out");
            Talk.Stop();
            Ui.Close();
            yield return Wait(.2f);
        }

        // ---------------------------------------------------------------- the lift
        static IEnumerator LiftComes()
        {
            foreach (var id in new[] { "lift_1", "lift_2" }) if (!S.projects.Contains(id)) S.projects.Add(id);
            Lift.Sync();
            P.Place(new Vector3(0, -270.2f, 11.2f), 0);
            yield return Wait(4);
            Expect(Interact.Current?.Label().Contains("lift") == true, "the lift comes down to the stop you're at");
            Lift.Ride(0);
            for (int f = 0; f < 700 && (f < 5 || Game.I.Riding); f++) yield return null;
            yield return Wait(.5f);
            Expect(P.Depth < 1 && P.grounded && !Game.I.Riding, "and takes you home");
        }

        // ---------------------------------------------------------------- ore for Pike
        static IEnumerator Bounties()
        {
            S.bounties.Clear(); S.pack.Clear(); S.stock.Clear(); S.hot.Clear();
            Stats.Dirty();
            Bounty Want(string ore, int need, float pay) => new Bounty { who = "pike", kind = "ore", target = ore, need = need, pay = pay, title = "Bring some", line = "" };
            var job = Want("copper", 5, 900);
            S.bounties.Add(job);
            S.bounties.Add(Want("silver", 2, 20));   // pays less than Marge does
            void Pick(string ore, int n) { for (int i = 0; i < n; i++) S.pack.Add("ore_" + ore); }
            Pick("copper", 3); Pick("coal", 2); Pick("silver", 1);
            double coal = Stats.Sell("ore_coal"), silver = Stats.Sell("ore_silver"), before = S.money;
            bool right = System.Math.Abs(Game.I.PackWorth - coal * 2 - silver) < .01;
            Game.I.SellPack();
            right &= System.Math.Abs(S.money - before - coal * 2 - silver) < .01 && job.have == 3 && S.pack.Count == 0 && !Game.I.CanTurnIn(job);
            Pick("copper", 4);
            right &= Game.I.CanTurnIn(job) && Game.I.PutBy().Count == 2;
            before = S.money;
            Game.I.TurnIn(job);
            double paid = S.money - before;
            right &= System.Math.Abs(paid - 900 * Stats.BountyMul) < .5 && S.pack.Count == 2 && !S.bounties.Contains(job);
            Game.I.TurnIn(job);   // a second press on the same button
            right &= S.pack.Count == 2 && S.money - before == paid;
            Expect(right, "ore Pike wants is put by when you sell, and he pays for it once");

            S.bounties.Clear(); S.pack.Clear();
            job = Want("tin", 6, 900);
            S.bounties.Add(job);
            Pick("tin", 4);
            Game.I.SellPack();
            before = S.money = 5000;
            float fee = Game.I.RerollCost(job);
            Game.I.Reroll(job);
            Expect(System.Math.Abs(S.money - before + fee - 4 * Stats.Sell("ore_tin")) < .01 && !S.bounties.Contains(job), "swapping a bounty pays you for what was put by");
            yield return null;
        }

        // ---------------------------------------------------------------- buying over the counter
        static IEnumerator Counter()
        {
            var root = Ui.I.doc.rootVisualElement;
            S.pack.Clear();
            S.maxDepth = 60;
            S.heads.RemoveAll(h => h != "trowel");
            S.head = "trowel";
            S.headSize.Clear(); S.gear.Clear(); S.projects.Clear();
            Stats.Dirty();
            VisualElement Button(string text) => root.Query(className: "btn").ToList().FirstOrDefault(b => b.Q<Label>()?.text.Contains(text) == true);
            foreach (var who in new[] { "marge", "dex", "finch", "juni", "mayor", "pike" })
            {
                S.money = 0;
                Ui.Show(who);
                yield return Frames(4);
                bool open = Ui.Open && root.Q(className: "panel") != null;
                var close = Button("Close");
                if (close != null) Click(close);
                yield return Frames(2);
                Expect(open && close != null && !Ui.Open, $"{Talk.NameOf(who)}'s counter opens and closes");
                Talk.Stop();
            }
            var motor = Content.GearOf("motor");
            float cost = Game.I.GearCost(motor);
            string tag = "$" + Ui.Money(cost);
            Ui.Show("dex");
            yield return Frames(4);
            var tab = root.Q("tab-gun");
            if (tab != null) Click(tab);
            yield return Frames(4);
            // short of money: the button saves for it instead
            var buy = root.Query(className: "tile").ToList().FirstOrDefault(t => t.Q<Label>(null, "t")?.text.StartsWith("Motor") == true)?.Query(className: "btn").ToList().FirstOrDefault(b => b.Q<Label>()?.text.Contains(tag) == true);
            bool found = buy != null;
            if (found) Click(buy);
            yield return Frames(4);
            bool pinned = S.goal == "gear_motor" && S.Gear("motor") == 0 && Goal.Current(Goal.All()).id == "gear_motor";
            S.money = cost;
            Game.Poke();
            yield return Frames(4);
            buy = root.Query(className: "tile").ToList().FirstOrDefault(t => t.Q<Label>(null, "t")?.text.StartsWith("Motor") == true)?.Query(className: "btn").ToList().FirstOrDefault(b => b.Q<Label>()?.text.Contains(tag) == true);
            if (buy != null) Click(buy);
            yield return Frames(4);
            Expect(found && pinned, "an upgrade you can't afford yet becomes your goal");
            Expect(S.Gear("motor") == 1 && S.money < 1 && S.goal == "", "and one press buys it once you can");
            Ui.Close();
            Talk.Stop();
            yield return Frames(2);
        }

        // ---------------------------------------------------------------- the radar
        static IEnumerator Rings()
        {
            Gear("radar", 5);
            Stats.Dirty();
            var at = new Vector3(7, -60, 3);
            for (int i = 0; i < 5; i++) Carve(new Vector3(at.x, at.y + .7f, at.z - i * .6f), 1.5f);
            P.Place(at, 180);
            yield return Wait(2);
            Talk.Stop();
            var near = Finds.I.Around(Game.I.Cam.transform.position, 12, false, 3).ToList();
            bool on = near.Count > 0;
            foreach (var n in near)
            {
                var v = (Vector3)n.p - Game.I.Cam.transform.position;
                P.yaw = Mathf.Atan2(v.x, v.z) * Mathf.Rad2Deg + 6;
                P.pitch = -Mathf.Asin(v.normalized.y) * Mathf.Rad2Deg;
                if (Mathf.Abs(P.pitch) > 80) continue;
                yield return Frames(25);
                var root = Ui.I.doc.rootVisualElement;
                var size = root.panel.visualTree.worldBound.size;
                var s = Game.I.Cam.WorldToViewportPoint((Vector3)n.p);
                var want = new Vector2(s.x * size.x, (1 - s.y) * size.y);
                float off = root.Query(className: "blip").ToList().Where(b => b.resolvedStyle.display != DisplayStyle.None).Select(b => (b.worldTransform.MultiplyPoint(Vector3.zero) - (Vector3)want).magnitude).DefaultIfEmpty(999).Min();
                if (off > 12) { on = false; Debug.Log($"[check] ring for {n.key ?? Content.Ores[n.ore].id} is {off:0} px off"); }
            }
            Expect(on, "the radar's rings sit right on the ore");

            // what you just picked up is written to the right of the crosshair, just where the name of a ring goes
            int names = 0, over = 0;
            var page = Ui.I.doc.rootVisualElement;
            foreach (var n in near)
            {
                var v = (Vector3)n.p - Game.I.Cam.transform.position;
                P.yaw = Mathf.Atan2(v.x, v.z) * Mathf.Rad2Deg - 1.4f;
                P.pitch = Mathf.Clamp(-Mathf.Asin(v.normalized.y) * Mathf.Rad2Deg - 2, -80, 80);
                for (int f = 0; f < 60; f++)
                {
                    if (f % 20 == 0) { Ui.Picked("ore_sand_dollar"); Ui.Picked("ore_sea_glass"); }
                    yield return null;
                    if (f < 20) continue;   // time to step aside
                    var rows = page.Query(className: "got").Where(Seen).ToList();
                    foreach (var tag in page.Query(className: "tag").Where(e => e.parent.ClassListContains("blip") && Seen(e)).ToList())
                    {
                        names++;
                        if (rows.Exists(r => r.worldBound.Overlaps(tag.worldBound))) over++;
                    }
                }
            }
            Expect(names > 20 && over == 0, $"a ring's name isn't written over what you just picked up ({over} of {names})");
            yield return Wait(.1f);
        }

        // ---------------------------------------------------------------- a whole vein in one bite
        /// Its chimes come one after another. Sixteen in the same instant came out far past full volume.
        static IEnumerator Vein()
        {
            int pack = S.Gear("pack");
            Gear("pack", 10);
            S.pack.Clear();
            yield return Wait(1);
            var vein = Finds.I.Around(Game.I.Cam.transform.position, 40, false, 16).Where(n => n.kind == Kind.Ore).ToList();
            foreach (var n in vein) Game.I.Collect(n);
            int waiting = Sfx.Waiting, left = waiting, most = 0;
            for (float t = Time.realtimeSinceStartup; left > 0 && Time.realtimeSinceStartup - t < 3;)
            {
                yield return null;
                most = Mathf.Max(most, left - Sfx.Waiting);
                left = Sfx.Waiting;
            }
            Expect(vein.Count > 8 && waiting > 3 && waiting < 10 && most == 1 && left == 0, $"a whole vein in one bite chimes one after another ({vein.Count} finds, {waiting} chimes, {most} at a time)");
            S.pack.Clear();
            Gear("pack", pack);
            Talk.Stop();
            Ui.Clean();
            yield return Wait(.5f);
        }

        // ---------------------------------------------------------------- the Field Book
        /// It opens on the knacks when you've earned a point you haven't looked at yet, and otherwise where you left it.
        static IEnumerator Book()
        {
            Ui.Close();
            yield return Frames(2);
            var root = Ui.I.doc.rootVisualElement;
            bool On(string id) => root.Q("tab-" + id)?.ClassListContains("on") == true;
            S.tutorial = false;
            S.knackPoints = 2; S.pointsSeen = 0;
            Ui.Book(); yield return Frames(2);
            bool first = On("knacks");
            Click(root.Q("tab-pack")); yield return Frames(2);
            Ui.Close(); yield return Frames(2);
            Ui.Book(); yield return Frames(2);
            bool stays = On("pack");
            Ui.Close(); yield return Frames(2);
            S.knackPoints++;
            Ui.Book(); yield return Frames(2);
            Expect(first && stays && On("knacks"), $"the Field Book opens on a knack point you haven't seen, and otherwise where you left it ({first} {stays} {On("knacks")})");
            Ui.Close(); yield return Frames(2);
        }

        // ---------------------------------------------------------------- the first errand
        /// A marker keeps clear of the talk box and the panels. Pushed off its spot like that its arrow would point at the
        /// wrong place (you'd dig a metre from the sea glass), so it has to say where to look instead.
        static IEnumerator Arrow()
        {
            S.tutorial = true;
            S.pack.Clear(); S.pack.Add("ore_sea_glass");
            P.Place(new Vector3(0, Town.Deck + .1f, 29), 0);   // too far from Marge for her prompt to take the marker's place
            yield return Wait(.5f);
            Talk.Stop();
            var to = Town.Folk["marge"].transform.position + Vector3.up * 2.25f;
            var root = Ui.I.doc.rootVisualElement;
            var size = root.panel.visualTree.worldBound.size;
            int arrows = 0, hints = 0;
            float worst = 0;
            for (float pitch = -70; pitch <= 70; pitch += 7)
            {
                var v = to - Game.I.Cam.transform.position;
                P.yaw = Mathf.Atan2(v.x, v.z) * Mathf.Rad2Deg;
                P.pitch = pitch;
                yield return Frames(3);
                var mark = root.Q(null, "waypoint");
                if (mark.resolvedStyle.display == DisplayStyle.None) continue;
                if (mark.Q(null, "point").resolvedStyle.display == DisplayStyle.None) { hints++; continue; }
                arrows++;
                worst = Mathf.Max(worst, Mathf.Abs((1 - Game.I.Cam.WorldToViewportPoint(to).y) * size.y - 24 - mark.worldBound.yMax));
            }
            Expect(arrows > 2 && hints > 2 && worst < 40, $"a marker's arrow only shows while it points at the right place ({arrows} arrows up to {worst:0} px off, {hints} times 'look up' or 'down')");
            S.tutorial = false;
            S.pack.Clear();
            yield return Wait(.1f);
        }
    }
}
