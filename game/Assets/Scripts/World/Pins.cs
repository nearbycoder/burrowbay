using System.Collections.Generic;
using Unity.Mathematics;
using UnityEngine;

namespace BB
{
    /// The four great iron pins that nail Grandmother Burrow down, one under each corner of the lot, all in the Heartstone.
    /// Dig the rock away all round one and she pushes it out like a splinter. The Heartpearl stays dim until all four are
    /// gone: the last job on the island, and one only the Quake Bore can do.
    public class Pins : MonoBehaviour
    {
        public static Pins I;
        public const int Count = 4;
        /// How much of the rock round a pin has to go before it comes loose, and what Juni pays for iron that old.
        public const float Enough = .8f, Pay = 1_200_000;
        const float Corner = 9.4f, First = 876, Step = 23;
        static readonly Color Rune = new Color(.36f, .95f, .72f);
        static State S => Game.S;

        class Pin
        {
            public Node n;
            public Transform t;
            public Vector3 home;
            public float free = -1, look, quiet, rattle, going = -1, v;
        }
        readonly List<Pin> pins = new List<Pin>();

        /// Down the corners of the lot like a winding stair, so the next one is always a side over and a bit deeper.
        public static float3 At(int i) => new float3(i is 0 or 1 ? Corner : -Corner, -(First + i * Step), i is 0 or 3 ? Corner : -Corner);
        static readonly long[] ids = new long[Count];
        public static long Id(int i) => ids[i] != 0 ? ids[i] : ids[i] = 1L << 62 | Finds.Fnv("pin_" + i);

        public static int Pulled { get { int k = 0; for (int i = 0; i < Count; i++) if (S.Taken(Id(i))) k++; return k; } }
        /// She's free to wake. (A save that had already reached her before there were pins counts as well.)
        public static bool Out => Pulled >= Count || S.Seen("ch.heart");

        /// Matches the pins to the save.
        public static void Sync()
        {
            if (I) Destroy(I.gameObject);
            I = new GameObject("Pins").AddComponent<Pins>();
            if (Out) return;
            foreach (var n in Finds.I.Specials) if (n.kind == Kind.Pin && !S.Taken(n.id)) I.Stand(n);
        }

        void Stand(Node n)
        {
            var t = new GameObject(n.key).transform;
            t.SetParent(transform);
            t.SetPositionAndRotation(n.p, Quaternion.Euler(4, 70 * (n.key[4] - '0'), 3));
            Lib.Spawn("anchor_pin", t.position, t.rotation, t, new Vector3(1.1f, 9, 1.1f), new Color(.35f, .25f, .22f));
            // you can bump into it and stand on its head, but the dig-gun's ray goes past it to the rock
            void Body(float y, float r, float h)
            {
                var g = new GameObject("body") { layer = Gates.Layer };
                g.transform.SetParent(t, false);
                var c = g.AddComponent<CapsuleCollider>();
                c.center = Vector3.up * y; c.radius = r; c.height = h;
            }
            Body(-.4f, .5f, 7.8f);
            Body(4.2f, 1.1f, 2.2f);
            var l = new GameObject("glow").AddComponent<Light>();
            l.transform.SetParent(t, false);
            l.transform.localPosition = new Vector3(0, 0, 1.1f);
            l.type = LightType.Point; l.range = 7; l.intensity = 5; l.color = Rune; l.shadows = LightShadows.None;
            t.gameObject.SetActive(false);
            pins.Add(new Pin { n = n, t = t, home = t.position });
        }

        /// How far along you are with digging this one free: 0 to 1, where 1 is enough for it to go.
        public static float Loose(Node n)
        {
            if (I) foreach (var p in I.pins) if (p.n == n) return Mathf.Clamp01(p.free / Enough);
            return 0;
        }

        /// The share of the rock right round the shaft that's gone.
        static float Free(Transform t)
        {
            const float R = 2;
            int open = 0, all = 0;
            for (float y = -3.8f; y < 3.3f; y += .7f)
                for (int a = 0; a < 8; a++)
                {
                    float s = a * Mathf.PI / 4;
                    all++;
                    if (!Ground.I.Solid(t.TransformPoint(new Vector3(Mathf.Sin(s) * R, y, Mathf.Cos(s) * R)))) open++;
                }
            return (float)open / all;
        }

        void Update()
        {
            var g = Game.I;
            if (g == null || !g.Playing || S == null) return;
            var eye = g.P.transform.position;
            float dt = Time.deltaTime;
            for (int i = pins.Count - 1; i >= 0; i--)
            {
                var p = pins[i];
                if (p.going >= 0) { if (Go(p, dt)) { Destroy(p.t.gameObject); pins.RemoveAt(i); } continue; }
                bool near = Mathf.Abs(eye.y - p.home.y) < 45;
                if (p.t.gameObject.activeSelf != near) p.t.gameObject.SetActive(near);
                if ((p.rattle = Mathf.MoveTowards(p.rattle, 0, dt * 3)) > 0) p.t.position = p.home + UnityEngine.Random.insideUnitSphere * (.03f * p.rattle);
                if ((eye - p.home).sqrMagnitude > 14 * 14 || (p.look -= dt) > 0) continue;
                p.look = .12f;
                float was = p.free;
                p.free = Free(p.t);
                if (p.free >= Enough) { Pull(p); continue; }
                if (was < 0 || p.free < was + .03f || Time.time < p.quiet) continue;
                // it rings a little higher the looser it gets
                p.quiet = Time.time + .3f;
                p.rattle = 1;
                Sfx.Play("forge_hammer", p.home, .5f, .55f + .5f * Loose(p.n));
            }
        }

        static readonly string[] Says =
        {
            "Somebody nailed this island down three hundred years ago. She's one nail lighter.",
            "Warm air blows up the hole it left, like a sigh.",
            "Everything is humming. One more to go.",
            "That's the last of them. Go down to the Heartpearl: she's awake.",
        };

        /// It's loose: pays you, and shoots up through the rock and away.
        void Pull(Pin p)
        {
            var g = Game.I;
            S.Take(p.n.id);
            p.going = 0;
            foreach (var c in p.t.GetComponentsInChildren<Collider>()) c.enabled = false;
            int k = Pulled;
            float pay = Stats.Nice(Pay);
            Sfx.Play("gate_rumble", p.home, 1);
            Sfx.Play("cave_in_rumble", p.home, .8f);
            Sfx.Play("heartbeat_low", null, 1);
            Music.Sting(k == Count ? "sting_set" : "sting_gate");
            Music.Duck(4);
            In.Rumble(.9f, .6f, 1.4f);
            g.Earn(pay, "chest");
            g.AddXp(2500);
            Ui.Pop(p.home, "+$" + Ui.Money(pay), new Color(1, .85f, .3f));
            Ui.Discover("Anchor pin", $"{k} of {Count} pulled", $"{Says[k - 1]}\nJuni pays ${Ui.Money(pay)} for the iron.", "anchor_pin", Rune);
            Talk.Bark("hum.pulse", true);
            g.Save();
            Game.Poke();
        }

        /// True once it's gone.
        static bool Go(Pin p, float dt)
        {
            const float Strain = 1.1f;
            float was = p.going;
            p.going += dt;
            var P = Game.I.P;
            float close = Mathf.InverseLerp(40, 8, Vector3.Distance(P.transform.position, p.home));
            if (p.going < Strain)
            {
                P.ShakeAmt = Mathf.Max(P.ShakeAmt, close * (.25f + .5f * p.going / Strain));
                p.t.position = p.home + UnityEngine.Random.insideUnitSphere * (.1f * p.going / Strain);
                return false;
            }
            if (was < Strain)
            {
                P.ShakeAmt = Mathf.Max(P.ShakeAmt, close);
                Sfx.Play("explosion", p.home, 1, .7f);
                Sfx.Play("recall_whoosh", p.home, 1, .7f);
                for (int i = 0; i < 4; i++) Vfx.Debris(p.home + p.t.up * (i * 1.6f - .5f), Content.At(-p.home.y).a, 16, 1.4f);
                Vfx.Sparks(p.home + p.t.up * 4.6f, 40);
            }
            p.v += dt * 46;
            p.t.position += p.t.up * (p.v * dt);
            p.t.Rotate(0, p.v * dt * 22, 0, Space.Self);
            return p.going > Strain + 2;
        }
    }
}
