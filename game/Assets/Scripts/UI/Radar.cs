using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace BB
{
    /// The ore radar. Every find in range wears a ring right where it is, seen through the rock: look at one and dig toward
    /// it. Finds off to the side wait as dots on a circle round the crosshair, which is the way to turn.
    public partial class Ui
    {
        class Blip
        {
            public VisualElement e, ring;
            public Label tag;
            public Node n;
            public bool wanted, left, named, key;
            public float alpha, dist, wide;
            public float pull, under, quiet;   // moved in from the edge, faded for something written over it, its name faded for another's
            public Vector2 at;
            public int told = -1;   // what its tag says now
            float half;
            public float big { set => half = (key ? 25 : 13) * value; }
            // in the radar's own measure, from the middle of the screen
            public Rect Ring => new Rect(at.x - half, at.y - half, half * 2, half * 2);
            public Rect Name => key ? new Rect(at.x - wide / 2, at.y + half + 2, wide, 24) : new Rect(left ? at.x - 24 - wide : at.x + 24, at.y - 13, wide, 24);
            public float Up => Mathf.Max(half, named ? 13 : 0);
            public float Down => key && named ? half + 26 : Up;
            public float Left => !named ? half : key ? Mathf.Max(half, wide / 2) : left ? 24 + wide : half;
            public float Right => !named ? half : key ? Mathf.Max(half, wide / 2) : left ? half : 24 + wide;
        }
        const int Near = 8, NearSonar = 40, Buried = 6;   // ores, ores with the sonar, and placed finds (they never compete)
        VisualElement radar;
        Blip aimed;
        readonly List<Blip> blips = new List<Blip>();
        readonly List<Node> heard = new List<Node>(), rich = new List<Node>();
        float scanT;
        /// A shard of the seal in your way is on the radar.
        public static bool HearsShard { get; private set; }

        void Radar()
        {
            var g = Game.I;
            bool on = g.P.Depth >= 1;
            // the scan walks every chunk in range, so it runs 8 times a second; the rings still move every frame
            if ((scanT -= Time.unscaledDeltaTime) <= 0 && Finds.I)
            {
                scanT = .125f;
                heard.Clear(); rich.Clear();
                if (on)
                {
                    bool sonar = g.SonarT > 0;
                    int tagged = Stats.Perk("radar", 10) ? 3 : Stats.Perk("radar", 5) ? 1 : 0;
                    float reach = Mathf.Max(Stats.Radar, sonar ? 30 : 0);
                    Finds.I.Scan(g.Cam.transform.position, reach, false, sonar ? NearSonar : Near, heard, tagged, rich);
                    foreach (var n in rich) if (!heard.Contains(n)) heard.Add(n);
                    Finds.I.Placed(g.Cam.transform.position, reach, Stats.RelicRadar, Stats.ChestRadar, Buried, heard);
                }
                HearsShard = heard.Exists(n => n.kind == Kind.Shard);
                foreach (var b in blips) b.wanted = false;
                foreach (var n in heard) BlipFor(n).wanted = true;
                Listen();
            }

            var cam = g.Cam.transform;
            var size = hud.layout.size;
            if (!(size.y > 10)) return;   // not laid out yet
            float focal = size.y * .5f / Mathf.Tan(g.Cam.fieldOfView * .5f * Mathf.Deg2Rad);
            // the circle, which stays clear of the depth panel however big the interface is
            float edge = Mathf.Min(Mathf.Min(size.x, size.y) * .31f, size.y * .5f - depthBox.worldBound.yMax - 30), bend = edge * .78f, range = Mathf.Max(6, Stats.Radar);
            float dt = Time.unscaledDeltaTime, closest = 60;
            Walls(size * .5f + radar.worldBound.position);
            Blip look = null;
            foreach (var b in blips)
            {
                if (b.n == null) continue;
                bool taken = Game.S.Taken(b.n.id), show = on && b.wanted && !taken;
                b.alpha = Mathf.MoveTowards(b.alpha, show ? 1 : 0, dt * (show ? 5 : 6));
                if (b.alpha <= 0 && !show) { b.n = null; b.e.Show(false); continue; }
                var v = cam.InverseTransformDirection((Vector3)b.n.p - cam.position);
                float dist = v.magnitude, flat = Mathf.Max(.0001f, Mathf.Sqrt(v.x * v.x + v.y * v.y));
                // where it really is on the screen, eased onto the circle when that's too far out (or behind you)
                float true_ = v.z > .05f ? flat / v.z * focal : 1e6f;
                float r = true_ < bend ? true_ : bend + (edge - bend) * (1 - Mathf.Exp((bend - true_) / (edge - bend)));
                var at = new Vector2(v.x, -v.y) * (r / flat);
                float side = Mathf.InverseLerp(bend, edge * 1.5f, true_), near = 1 - Mathf.Clamp01(dist / range);
                bool key = b.n.kind is Kind.Shard or Kind.Pin, best = key || rich.Contains(b.n);
                float big = Mathf.Lerp(.62f + near * .75f, best ? .6f : .36f, side);
                if (key) big = Mathf.Max(big, .85f);
                if (taken) big *= 1.9f - b.alpha * .9f;   // a burst as it's dug out
                b.ring.style.scale = new Scale(new Vector3(big, big, 1));
                b.key = key; b.big = big; b.dist = dist;
                // it comes in towards the middle to stay clear of what's written above and below
                float pull = Clear(b, at);
                b.pull = b.pull <= 0 ? pull : Mathf.Lerp(b.pull, pull, 1 - Mathf.Exp(-dt * 14));
                b.at = at *= b.pull;
                b.e.style.translate = new Translate(size.x * .5f + at.x, size.y * .5f + at.y);
                if (key) b.tag.style.translate = new Translate(0, 25 * (big - 1));   // just under its ring, whatever size that is
                b.e.style.opacity = b.alpha * (1 - b.under) * (best ? 1 : Mathf.Lerp(.55f + near * .45f, .6f, side));
                if (r < closest && show) { closest = r; look = b; }
                // shards and the richest ores wear their names, and so does whatever you're looking straight at
                bool named = show && (best || b == aimed && (Stats.Radar > 6.5f || g.SonarT > 0));
                // two of them in the same direction: only the nearer one says how far
                if (key) foreach (var o in blips) if (o != b && o.n != null && o.n.kind == b.n.kind && o.wanted && o.dist < dist && (o.at - b.at).sqrMagnitude < 44 * 44) named = false;
                b.tag.Show(b.named = named);
                if (!named) continue;
                // out to the side it's on, or over to the left while what you just picked up is written on the right
                bool left = Mathf.Abs(at.x) > 14 ? at.x < 0 : b.left;
                if (!left && !key && Hits(lines, new Rect(at.x + 24, at.y - 13, Mathf.Max(b.wide, 90), 24))) left = true;
                if (b.left != left) { b.left = left; b.tag.On("left", left); }
                int m = Mathf.RoundToInt(dist);
                bool brief = key && b != aimed;   // their picture says what they are
                int loose = b.n.kind == Kind.Pin && dist < 10 ? Mathf.RoundToInt(Pins.Loose(b.n) * 100) : 0;   // at a pin: how the digging's going
                int says = loose > 0 ? -2 - loose : m * 2 + (brief ? 1 : 0);
                if (says == b.told) continue;
                b.told = says;
                string t = loose > 0 ? $"{loose}% dug free" : brief ? $"{m} m" : $"{Called(b.n)}  {m} m";
                b.tag.Set(t);
                b.wide = t.Length * (key ? 11 : 10);
            }
            aimed = look;
            Tidy(dt);
        }

        // ---------------------------------------------------------------- nothing is written over anything else
        readonly List<Rect> walls = new List<Rect>(), covers = new List<Rect>(), lines = new List<Rect>(), tags = new List<Rect>(), claimed = new List<Rect>();
        Vector2 middle;
        /// The title of a new layer, the card of a find, whoever is talking, the notices and the tips, measured from the middle of the screen.
        void Walls(Vector2 mid)
        {
            middle = mid;
            walls.Clear(); covers.Clear(); lines.Clear();
            Wall(walls, banner, banA); Wall(walls, banner, banB);
            Wall(walls, card, cardBox);
            Wall(walls, talk, talk);
            Wall(walls, tipbox, tipbox); Wall(walls, lesson, lesson);
            for (int i = 0; i < toasts.childCount; i++) Wall(walls, toasts[i], toasts[i]);
            Wall(covers, promptBox, promptT); Wall(covers, marker, marker);   // these come and go: a ring behind one hides instead of moving
            foreach (var g in got) if (g.left > 0) Wall(lines, g.e, g.e);   // what you've just picked up, which only the names keep clear of
        }
        void Wall(List<Rect> list, VisualElement whole, VisualElement box)
        {
            if (whole.resolvedStyle.opacity < .02f || whole.resolvedStyle.display == DisplayStyle.None) return;   // until the last of it has faded
            var r = box.worldBound;
            r.position -= middle;
            if (r.width > 1) list.Add(r);
        }
        /// How much of the way out a marker can go before it runs into one of them.
        float Clear(Blip b, Vector2 at)
        {
            float k = 1;
            foreach (var w in walls)
            {
                float into = 0, outof = 1;
                if (Cross(at.x, w.xMin - b.Right - 8, w.xMax + b.Left + 8, ref into, ref outof) && Cross(at.y, w.yMin - b.Down - 8, w.yMax + b.Up + 8, ref into, ref outof) && outof >= 1) k = Mathf.Min(k, into);
            }
            return Mathf.Max(k, Mathf.Min(1, 56 / Mathf.Max(1, at.magnitude)));   // never right onto the crosshair
        }
        /// Where a line from the middle to 'd' enters and leaves a stretch, on one axis.
        static bool Cross(float d, float lo, float hi, ref float into, ref float outof)
        {
            if (Mathf.Abs(d) < .01f) return lo < 0 && hi > 0;
            float a = lo / d, b = hi / d;
            into = Mathf.Max(into, Mathf.Min(a, b)); outof = Mathf.Min(outof, Mathf.Max(a, b));
            return into < outof;
        }
        /// What still lies under one fades. And a name steps back for the marker of a shard or a pin, or for a name that matters more.
        void Tidy(float dt)
        {
            tags.Clear();
            foreach (var b in blips) if (b.n != null && b.key && b.named) tags.Add(b.Name);
            foreach (var b in blips)
                if (b.n != null) b.under = Mathf.MoveTowards(b.under, Hits(walls, b.Ring) || Hits(covers, b.Ring) || b.named && Hits(walls, b.Name) || !b.key && Hits(tags, b.Ring) ? 1 : 0, dt * 5);
            claimed.Clear();
            claimed.AddRange(lines); claimed.AddRange(covers); claimed.AddRange(floats);
            foreach (var b in blips) if (b.n != null && b.key && b.wanted) claimed.Add(b.Ring);
            for (int turn = 0; turn < 3; turn++)   // shards and pins first, then what you're looking at, then the rich ones
                foreach (var b in blips)
                {
                    if (b.n == null || !b.named || (b.key ? 0 : b == aimed ? 1 : 2) != turn) continue;
                    var at = b.Name;
                    bool late = Hits(claimed, b.quiet > 0 ? new Rect(at.x - 6, at.y, at.width + 12, at.height + 5) : at);
                    if (!late) claimed.Add(at);
                    b.quiet = Mathf.MoveTowards(b.quiet, late ? 1 : 0, dt * 8);
                    b.tag.style.opacity = 1 - b.quiet;
                }
        }
        static bool Hits(List<Rect> l, Rect r) { foreach (var c in l) if (c.Overlaps(r)) return true; return false; }

        Blip BlipFor(Node n)
        {
            Blip b = null;
            foreach (var x in blips) { if (x.n == n) return x; if (x.n == null) b ??= x; }
            if (b == null)
            {
                var e = radar.E("blip");
                blips.Add(b = new Blip { e = e, ring = e.E("ring"), tag = e.L("", "tag outline hide") });
            }
            b.n = n; b.alpha = b.pull = b.under = b.quiet = 0; b.named = false; b.told = -1;
            b.tag.style.translate = new Translate(0, 0);
            b.e.Show(true);
            b.e.On("relic", n.kind is Kind.Relic or Kind.Journal);
            b.e.On("chest", n.kind is Kind.Chest or Kind.Bank);
            b.e.On("shard", n.kind is Kind.Shard or Kind.Pin);
            if (n.kind == Kind.Shard) b.ring.SetIcon("sigil_" + n.key[1]);
            else if (n.kind == Kind.Pin) b.ring.SetIcon("anchor_pin");
            else b.ring.style.backgroundImage = StyleKeyword.Null;
            var s = b.ring.style;
            if (n.kind != Kind.Ore) s.borderTopColor = s.borderBottomColor = s.borderLeftColor = s.borderRightColor = StyleKeyword.Null;
            else
            {
                var c = Content.Ores[n.ore].tint;
                float lum = c.r * .3f + c.g * .6f + c.b * .1f;
                if (lum < .5f) c = Color.Lerp(c, Color.white, (.5f - lum) * .8f);   // coal's own colour would vanish against the rock
                s.borderTopColor = s.borderBottomColor = s.borderLeftColor = s.borderRightColor = c;
            }
            return b;
        }
        static string Called(Node n) => n.kind switch
        {
            Kind.Ore => Content.Ores[n.ore].name, Kind.Chest => "Chest", Kind.Bank => "Gull bank", Kind.Shard => "Sigil shard", Kind.Pin => "Anchor pin", Kind.Journal => "Journal page", _ => "Relic",
        };

        // ---------------------------------------------------------------- pings
        readonly HashSet<long> pinged = new HashSet<long>();
        float silence = 9, pingGap;
        /// A ping means news: the first find after a quiet spell, a new richest one, or something somebody buried. It never just beeps.
        void Listen()
        {
            pingGap -= .125f;
            bool news = heard.Count > 0 && silence > 2, special = false;
            silence = heard.Count > 0 ? 0 : silence + .125f;
            foreach (var n in heard) if (n.kind != Kind.Ore && pinged.Add(n.id)) special = true;
            foreach (var n in rich) if (pinged.Add(n.id)) news = true;
            if (pinged.Count > 4000) pinged.Clear();
            if (special) Sfx.Play("radar_ping_near", null, .34f, 1.12f);
            else if (news && pingGap <= 0) Sfx.Play("radar_ping_far", null, .2f);
            else return;
            pingGap = 2.5f;
        }
    }
}
