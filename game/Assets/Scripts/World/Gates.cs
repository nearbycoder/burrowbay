using System.Collections.Generic;
using System.Linq;
using Unity.Mathematics;
using UnityEngine;

namespace BB
{
    /// The four seals at 180, 370, 600 and 850 m. A whole layer of the lot is locked until three sigil shards sit in the
    /// gate's sockets; then the iris opens and the seal is gone for good.
    public class Gates : MonoBehaviour
    {
        public static Gates I;
        public const float Band = .75f;
        static readonly string[] Models = { "gate_1_fossil", "gate_2_ember", "gate_3_crystal", "gate_4_machine" };
        class Gate
        {
            public int n;
            public Transform root;
            public readonly List<Transform> leaves = new List<Transform>();
            public readonly List<Quaternion> leafRest = new List<Quaternion>();
            public readonly List<Vector3> leafPos = new List<Vector3>();
            public readonly List<Transform> sockets = new List<Transform>();
            public readonly List<GameObject> shards = new List<GameObject>();
            public Light glow;
            public float open;    // 0 closed … 1 open
            public bool opening;
        }
        readonly List<Gate> gates = new List<Gate>();
        static State S => Game.S;

        public static void Build()
        {
            var go = new GameObject("Gates");
            I = go.AddComponent<Gates>();
            for (int i = 0; i < 4; i++) I.Make(i + 1);
        }

        static float Plate(int n) => -Content.Gates[n - 1] + Band;

        /// The seal in your way, or 0 when they're all open.
        public static int Next { get { for (int n = 1; n <= Content.Gates.Length; n++) if (!S.gatesOpen.Contains(n)) return n; return 0; } }
        /// You've stood on seal n, so Dex has told you about its shards and the radar is tuned to them.
        public static bool Stood(int n) => n > 0 && S.Seen(Heard[n]);
        static readonly string[] Heard = { "", "ch.gate.1", "ch.gate.2", "ch.gate.3", "ch.gate.4" };
        /// How many of seal n's three shards you've dug up.
        public static int Found(int n) => Count(S.shards, n);
        static int Count(List<string> l, int n) { int k = 0; foreach (var s in l) if (s[1] - '0' == n) k++; return k; }
        /// Where seal n's shards start, in metres down. They lie between here and the seal, one in each third.
        public static float Top(int n) => n == 1 ? 110 : Content.Gates[n - 2] + 8;

        void Make(int n)
        {
            var g = new Gate { n = n };
            // the slab sits on the seal; its walkable top is 1.5 m up
            g.root = Lib.Spawn(Models[n - 1], new Vector3(0, Plate(n) - .1f, 0), Quaternion.identity, transform, new Vector3(12, 1.5f, 12), new Color(.5f, .55f, .6f)).transform;
            foreach (var mf in g.root.GetComponentsInChildren<MeshFilter>())
            {
                var mc = mf.gameObject.AddComponent<MeshCollider>();
                mc.sharedMesh = mf.sharedMesh;
                mf.gameObject.layer = Layer;   // you stand on it, but the dig-gun's ray goes past it
            }
            foreach (var t in g.root.GetComponentsInChildren<Transform>())
            {
                if (t.name.StartsWith("Leaf")) { g.leaves.Add(t); g.leafRest.Add(t.localRotation); g.leafPos.Add(t.localPosition); }
                if (t.name.StartsWith("Socket")) g.sockets.Add(t);
            }
            g.sockets.Sort((a, b) => string.CompareOrdinal(a.name, b.name));
            // no sockets in the model: three around the edge
            for (int i = g.sockets.Count; i < 3; i++)
            {
                var s = new GameObject("Socket_" + i).transform;
                s.SetParent(g.root, false);
                float a = i * Mathf.PI * 2 / 3;
                s.localPosition = new Vector3(Mathf.Sin(a) * 3.6f, .05f, Mathf.Cos(a) * 3.6f);
                Lib.Spawn("sigil_socket", s.position, s.rotation, s, new Vector3(.6f, .15f, .6f), new Color(.3f, .3f, .35f));
                g.sockets.Add(s);
            }
            g.glow = new GameObject("Glow").AddComponent<Light>();
            g.glow.transform.SetParent(g.root, false);
            g.glow.transform.localPosition = Vector3.up * 1.5f;
            g.glow.type = LightType.Point; g.glow.range = 9; g.glow.intensity = .8f; g.glow.color = new Color(.5f, .95f, 1f); g.glow.shadows = LightShadows.None;
            for (int i = 0; i < 3; i++)
            {
                int k = i;
                Interact.Add(() => g.sockets[k].position + Vector3.up * .4f, 3.2f, () => Label(g, k), () => Place(g, k), () => !S.gatesOpen.Contains(n));
            }
            gates.Add(g);
        }

        /// Sets every shard carried for gate n (the play-test bot).
        public static void Offer(int n)
        {
            var g = I ? I.gates.Find(x => x.n == n) : null;
            if (g == null) return;
            for (int i = 0; i < 3; i++) I.Place(g, i);
        }

        public const int Layer = 9;

        static string Key(int n, int i) => $"g{n}_{i}";

        string Label(Gate g, int i)
        {
            if (S.placedShards.Contains(Key(g.n, i))) return "A sigil shard hums here";
            return Carried(g.n) > 0 ? "Set a sigil shard" : $"Empty socket  ·  {Found(g.n)} of 3 shards found";
        }

        /// Shards found for gate n that aren't in a socket yet. Any shard fits any of its gate's sockets.
        public static int Carried(int n) => Found(n) - Count(S.placedShards, n);

        void Place(Gate g, int i)
        {
            if (S.placedShards.Contains(Key(g.n, i))) return;
            if (Carried(g.n) <= 0) { Sfx.Play("ui_deny", null, .6f); return; }
            S.placedShards.Add(Key(g.n, i));
            ShowShard(g, i);
            Sfx.Play("sigil_place", g.sockets[i].position, 1);
            Game.I.P.ShakeAmt = .3f;
            if (Enumerable.Range(0, 3).All(k => S.placedShards.Contains(Key(g.n, k)))) Open(g);
            Game.Poke();
        }

        void ShowShard(Gate g, int i)
        {
            while (g.shards.Count <= i) g.shards.Add(null);
            if (g.shards[i]) return;
            var s = g.sockets[i];
            // the socket cups are carved into leaves 1, 3 and 5, so the shard rides its leaf when the iris opens
            var parent = g.leaves.Count > i * 2 + 1 ? g.leaves.Find(l => l.name.StartsWith("Leaf_" + (i * 2 + 1))) ?? s : s;
            g.shards[i] = Lib.Spawn("sigil_shard_" + g.n, s.position + Vector3.up * .03f, s.rotation * Quaternion.Euler(0, 120 * i, 0), parent, new Vector3(.35f, .08f, .35f), new Color(.4f, 1, .9f));
        }

        void Open(Gate g)
        {
            if (S.gatesOpen.Contains(g.n)) return;
            S.gatesOpen.Add(g.n);
            g.opening = true;
            Sfx.Play("gate_rumble", g.root.position, 1);
            Sfx.Play("gate_open", g.root.position, 1);
            Sfx.Play("cave_in_rumble", g.root.position, .7f);
            Music.Sting("sting_gate");
            Music.Duck(4);
            In.Rumble(.6f, .4f, 1.5f);
            Story.GateOpened(g.n);
            Game.I.AddXp(500 * g.n);
            Ui.Banner("The seal is open", $"{Content.Gates[g.n - 1]:0} m", new Color(.5f, 1, .95f));
        }

        /// Is this point inside a seal that's still shut?
        public static bool SealedAt(float3 p)
        {
            if (S == null) return false;
            float depth = -p.y;
            for (int i = 0; i < 4; i++)
                if (math.abs(depth - Content.Gates[i]) < Band && !S.gatesOpen.Contains(i + 1)) return true;
            return false;
        }

        /// Matches the gates to the save.
        public static void Sync()
        {
            if (!I) return;
            foreach (var g in I.gates)
            {
                for (int i = 0; i < g.shards.Count; i++) if (g.shards[i]) Destroy(g.shards[i]);
                g.shards.Clear();
                for (int i = 0; i < 3; i++) if (S.placedShards.Contains(Key(g.n, i))) I.ShowShard(g, i);
                bool open = S.gatesOpen.Contains(g.n);
                g.open = open ? 1 : 0;
                g.opening = false;
                I.Pose(g);
            }
            Pebble.Sync();
        }

        void Pose(Gate g)
        {
            float k = Mathf.SmoothStep(0, 1, g.open);
            // each leaf turns about its pivot on the rim, like a camera aperture
            for (int i = 0; i < g.leaves.Count; i++)
            {
                var l = g.leaves[i];
                l.localRotation = Quaternion.AngleAxis(k * 75, Vector3.up) * g.leafRest[i];
                foreach (var c in l.GetComponentsInChildren<Collider>()) c.enabled = k < .5f;
            }
            g.glow.intensity = Mathf.Lerp(.8f + Mathf.Sin(Time.time * 2) * .2f, 0, k);
        }

        void Update()
        {
            if (S == null) return;
            foreach (var g in gates)
            {
                if (g.opening)
                {
                    g.open = Mathf.MoveTowards(g.open, 1, Time.deltaTime / 3.2f);
                    Game.I.P.ShakeAmt = Mathf.Max(Game.I.P.ShakeAmt, .25f * (1 - g.open));
                    if (g.open >= 1)
                    {
                        g.opening = false;
                        // the hole under the iris
                        float d = Content.Gates[g.n - 1];
                        // just the plate: what's under it you still dig with your own head
                        for (float y = d - Band - .5f; y <= d - Band + .3f; y += .4f)
                            Ground.I.Carve(new float3(0, -y, 0), 4.2f, 99, true);
                    }
                }
                if (g.opening || g.open < 1 && Mathf.Abs(Game.I.P.Depth - Content.Gates[g.n - 1]) < 40) Pose(g);
                g.root.gameObject.SetActive(Mathf.Abs(Game.I.P.Depth - Content.Gates[g.n - 1]) < 80);
            }
        }
    }

    /// The mole-person who lives just under the second gate, and later keeps a shop there.
    public static class Pebble
    {
        public static readonly Vector3 Home = new Vector3(10, -377.5f, 10);
        static Npc npc;
        static GameObject room;

        public static void Sync()
        {
            var S = Game.S;
            bool here = S.gatesOpen.Contains(2);
            if (!here) { if (room) Object.Destroy(room); return; }
            if (!S.Seen("pebble_room"))
            {
                S.seen.Add("pebble_room");
                Ground.I.Carve(new float3(Home.x, Home.y + 1.4f, Home.z), 3.2f, 99, true);
                Ground.I.Carve(new float3(Home.x - 2.5f, Home.y + 1.4f, Home.z - 2.5f), 2.4f, 99, true);
            }
            if (room) return;
            room = new GameObject("Pebble's Burrow");
            npc = Npc.Make("pebble", Home + Vector3.down * .2f, 225);
            npc.transform.SetParent(room.transform, true);
            npc.gameObject.AddComponent<Settle>();   // the burrow's floor is wherever the carve left it
            var l = new GameObject("Lamp").AddComponent<Light>();
            l.transform.SetParent(room.transform);
            l.transform.position = Home + new Vector3(.6f, .7f, -.6f);   // the burrow floor sits about 1.8 m under Home
            l.type = LightType.Point; l.range = 9; l.intensity = 9; l.color = new Color(1, .75f, .45f);
            // her lamp stands on the floor beside her
            var lamp = Lib.Spawn("item_lamp", Home + new Vector3(1.2f, .5f, -.8f), Quaternion.identity, room.transform, Vector3.one * .3f, new Color(1, .8f, .5f));
            lamp.AddComponent<Settle>();
            Interact.Add(() => npc.transform.position + Vector3.up, 3.4f, () => "Talk to Pebble", () =>
            {
                if (Game.S.Has("burrow")) Ui.Shop("pebble");
                else
                {
                    Story.Visit("pebble");
                    Ui.Toast("Fund \"Pebble's Burrow\" at the Mayor's kiosk and Pebble will trade down here.", "project_burrow");
                }
            }, () => room);
        }
    }
}
