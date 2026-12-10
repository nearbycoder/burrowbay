using System.Collections.Generic;
using Unity.Mathematics;
using UnityEngine;

namespace BB
{
    /// Supplies you use with the right button: lamps and ladders you leave behind, flares, dynamite, med kits and the rest.
    public class Gadgets : MonoBehaviour
    {
        public static Gadgets I;
        readonly List<(Placed p, GameObject go)> shown = new List<(Placed, GameObject)>();
        float useT;
        static State S => Game.S;

        public static void Boot()
        {
            I = new GameObject("Gadgets").AddComponent<Gadgets>();
        }

        /// Rebuilds lamps and ladders from the save.
        public static void Sync()
        {
            if (!I) Boot();
            foreach (var (_, go) in I.shown) if (go) Destroy(go);
            I.shown.Clear();
            Ladder.All.Clear();
            foreach (var p in S.placed) I.Show(p);
        }

        void Show(Placed p)
        {
            GameObject go;
            if (p.kind == "lamp")
            {
                go = Lib.Spawn("item_lamp", p.p, p.r, transform, Vector3.one * .25f, new Color(1, .85f, .5f));
                var l = new GameObject("Light").AddComponent<Light>();
                l.transform.SetParent(go.transform, false);
                l.transform.position = go.transform.position + go.transform.up * .45f;   // out from the wall, so it washes the rock instead of burning a spot into it
                l.type = LightType.Point; l.range = 11; l.intensity = 2f; l.color = new Color(1, .82f, .55f);
                l.shadows = LightShadows.None;
                l.renderMode = LightRenderMode.Auto;
            }
            else
            {
                go = new GameObject("Ladder");
                go.transform.SetParent(transform);
                go.transform.SetPositionAndRotation(p.p, p.r);
                for (int i = 0; i < 8; i++)
                    Lib.Spawn("ladder_segment", p.p + Vector3.down * (i + 1), p.r, go.transform, new Vector3(.6f, 1, .06f), new Color(.7f, .55f, .35f));
                Ladder.All.Add(new Ladder { top = p.p, bottom = p.p + Vector3.down * Ladder.Length, normal = p.r * Vector3.back });
            }
            shown.Add((p, go));
        }

        void Update()
        {
            var g = Game.I;
            if (g == null || !g.Playing || g.Busy) return;
            useT -= Time.deltaTime;
            if (!In.AltDown || useT > 0) return;
            var id = Ui.Selected;
            if (id == null || S.Items(id) <= 0) return;
            if (Use(id)) { S.Add(S.items, id, -1); useT = .25f; Game.Poke(); }
        }

        /// Uses one of an item straight away (the play-test bot).
        public static bool UseNow(string id)
        {
            if (!I || S.Items(id) <= 0 || !I.Use(id)) return false;
            S.Add(S.items, id, -1);
            Game.Poke();
            return true;
        }

        bool Aim(float reach, out RaycastHit hit)
        {
            var cam = Game.I.Cam.transform;
            return Physics.Raycast(cam.position, cam.forward, out hit, reach, Game.I.GroundMask, QueryTriggerInteraction.Ignore);
        }

        public bool Use(string id)
        {
            var g = Game.I;
            var p = g.P;
            var cam = g.Cam.transform;
            switch (id)
            {
                case "lamp":
                {
                    if (!Aim(4.5f, out var hit)) { Ui.Toast("Point at a wall to stick a lamp.", "item_lamp"); return false; }
                    var pl = new Placed { kind = "lamp", p = hit.point + hit.normal * .08f, r = Quaternion.FromToRotation(Vector3.up, hit.normal) };
                    S.placed.Add(pl);
                    Show(pl);
                    S.lampsPlaced++;
                    g.Bounties("lamps", null, 1);
                    Sfx.Play("lamp_place", hit.point, .8f);
                    return true;
                }
                case "ladder":
                {
                    if (!Aim(4.5f, out var hit) || Mathf.Abs(hit.normal.y) > .7f) { Ui.Toast("Point at a wall to hang a ladder.", "item_ladder"); return false; }
                    // it hangs from the lip of the wall you point at, so it works from the bottom of a pit as well as the top;
                    // a wall taller than the ladder gets it as high as it reaches (climb up and hang the next one)
                    var n = new Vector3(hit.normal.x, 0, hit.normal.z).normalized;
                    var foot = hit.point + n * .35f;
                    float floor = Mathf.Min(hit.point.y, p.transform.position.y);
                    float lift = Ladder.Length;
                    for (float h = 0; h <= Ladder.Length; h += .25f)
                        if (!Physics.Raycast(foot + Vector3.up * h, -n, .8f, g.GroundMask, QueryTriggerInteraction.Ignore)) { lift = h; break; }
                    float topY = Mathf.Min(foot.y + lift + .15f, floor + Ladder.Length);
                    var top = new Vector3(foot.x, Mathf.Max(topY, hit.point.y), foot.z);
                    var pl = new Placed { kind = "ladder", p = top, r = Quaternion.LookRotation(-n) };
                    S.placed.Add(pl);
                    Show(pl);
                    Sfx.Play("ladder_place", hit.point, .8f);
                    return true;
                }
                case "flare":
                    Vfx.Throw("item_flare", cam.position + cam.forward * .5f, cam.forward * 14 + Vector3.up * 2, 22, f => { }, new Color(1, .3f, .25f), 14);
                    Sfx.Play("flare_ignite", cam.position, .8f);
                    return true;
                case "medkit":
                    if (p.hp >= Stats.Hp(p.Depth) - 1) return false;
                    p.hp = Stats.Hp(p.Depth);
                    Sfx.Play("medkit", null, .9f);
                    Ui.Toast("Patched up.", "item_medkit");
                    return true;
                case "dynamite":
                    Sfx.Play("dynamite_fuse_loop", cam.position, .7f);
                    Vfx.Throw("item_dynamite", cam.position + cam.forward * .5f, cam.forward * 11 + Vector3.up * 3, 2.6f, Boom, new Color(1, .6f, .2f), 2);
                    return true;
                case "sonar":
                    g.SonarT = 25;
                    Sfx.Play("sonar_ping", null, 1);
                    Ui.Toast("Sonar: every ore within 30 m shows on the radar for 25 s.", "item_sonar");
                    return true;
                case "recall":
                    Sfx.Play("recall_whoosh", null, 1);
                    g.Recall();
                    return true;
                case "magnet":
                    Sfx.Play("magnet_hum", null, 1);
                    Vfx.Magnet(p.transform.position, 18);
                    var gm = Game.I;
                    foreach (var n in gm.F.Touch(p.transform.position + Vector3.up, 18, gm.InSight).ToArray()) gm.Collect(n);
                    return true;
                case "coolant":
                    p.heat = 0;
                    g.CoolT = 20;
                    Sfx.Play("coolant_drink", null, 1);
                    Ui.Toast("Ahh. Cool for 20 seconds.", "item_coolant");
                    return true;
                case "clam":
                    g.ClamT = 60;
                    Sfx.Play("clam_lucky", null, 1);
                    Ui.Toast("Lucky Clam! Double ore for 60 seconds.", "item_clam");
                    return true;
            }
            return false;
        }

        static void Boom(Vector3 at)
        {
            var g = Game.I;
            var res = Ground.I.Carve(at, 3.2f, Stats.Tier);   // never harder than your head: it can't skip a tier
            foreach (var n in g.F.Hit(at, 3.4f)) g.Collect(n);
            Vfx.Explode(at);
            Sfx.Play("explosion", at, 1);
            float d = Vector3.Distance(at, g.P.transform.position + Vector3.up);
            g.P.ShakeAmt = Mathf.Clamp01(1.4f - d / 12);
            In.Rumble(.9f, .6f, .4f);
            if (d < 4) g.P.Hurt((4 - d) * 18, "boom");
            if (res.Removed > 0) g.Dug(res, at, 3.2f);
        }
    }

    /// A rope ladder you can climb.
    public class Ladder
    {
        public static readonly List<Ladder> All = new List<Ladder>();
        public const float Length = 8.2f;
        public Vector3 top, bottom, normal;
        public static bool Near(Vector3 p, out Ladder l)
        {
            foreach (var x in All)
            {
                if (p.y > x.top.y + .2f || p.y < x.bottom.y - .4f) continue;
                var flat = new Vector2(p.x - x.top.x, p.z - x.top.z);
                if (flat.magnitude < .75f) { l = x; return true; }
            }
            l = null;
            return false;
        }
    }
}
