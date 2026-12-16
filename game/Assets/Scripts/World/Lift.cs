using System.Collections.Generic;
using Unity.Mathematics;
using UnityEngine;

namespace BB
{
    /// The lift: a headframe at the north edge of Lot 9 and a cage that drops to every station the town has paid for.
    [DefaultExecutionOrder(20)]
    public class Lift : MonoBehaviour
    {
        public static Lift I;
        public static readonly Vector3 Shaft = new Vector3(0, 0, 14);
        public const float Half = 1.5f;
        public static readonly float[] Stations = { 100, 270, 480, 720, 845 };
        Transform tower, cage, wheel, drum, cable;
        readonly List<(Transform t, Quaternion shut, float up)> bars = new List<(Transform, Quaternion, float)>();
        float open = 1;           // the safety bars at either end of the cage: 1 is up and out of the way
        float cageY;              // world y of the cage floor
        float rideFrom, rideTo, rideT, rideLen;
        bool riding;

        public static void Build(Transform parent)
        {
            var go = new GameObject("Lift");
            go.transform.SetParent(parent);
            I = go.AddComponent<Lift>();
            I.tower = Lib.Spawn("lift_tower", Shaft, Quaternion.Euler(0, 180, 0), go.transform, new Vector3(4.4f, 12, .4f), new Color(.5f, .4f, .3f)).transform;
            I.cage = Lib.Spawn("lift_cage", Shaft + Vector3.up * .02f, Quaternion.Euler(0, 180, 0), go.transform, new Vector3(2.6f, .2f, 2.6f), new Color(.6f, .55f, .45f)).transform;
            // the cage floor is something you can stand on
            var floor = new GameObject("Floor").AddComponent<BoxCollider>();
            floor.transform.SetParent(I.cage, false);
            floor.center = new Vector3(0, .09f, 0);
            floor.size = new Vector3(2.6f, .18f, 2.6f);
            foreach (var t in I.tower.GetComponentsInChildren<Transform>())
            {
                if (t.name.StartsWith("Wheel")) I.wheel = t;
                if (t.name.StartsWith("Drum")) I.drum = t;
                if (t.name.StartsWith("Cable")) I.cable = t;
            }
            foreach (var r in I.cage.GetComponentsInChildren<Renderer>())
                if (r.name.StartsWith("Bar")) I.bars.Add((r.transform, r.transform.rotation, Mathf.Sign(r.bounds.center.x - r.transform.position.x) * 84));
            I.Bars(1);
            I.cageY = 0;
            I.gameObject.SetActive(false);
            // the cage comes to whichever stop you're near, so getting in is all there is to it
            Interact.Add(() => I.cage.position + Vector3.up * 1.2f, 3.4f, () => "Ride the lift", () => Ui.Show("lift"), () => I.gameObject.activeSelf && !I.riding && I.Here);
        }

        /// Shows the lift once the first station is built, and digs the shaft down to every station.
        public static void Sync()
        {
            if (!I) return;
            var S = Game.S;
            bool any = S.Has("lift_1");
            I.gameObject.SetActive(any);
            for (int i = 0; i < Stations.Length; i++)
            {
                if (!S.Has("lift_" + (i + 1))) break;
                string key = "shaft_" + (i + 1);
                if (S.Seen(key)) continue;
                S.seen.Add(key);
                float from = i == 0 ? -2 : Stations[i - 1] - 2, to = Stations[i];
                Dig(from, to);
            }
            if (!I.riding) I.SetCage(Mathf.Min(I.cageY, 0));
        }

        static void Dig(float from, float to)
        {
            var g = Ground.I;
            for (float d = math.max(0, from); d <= to + 2.8f; d += .7f)
                g.Carve(new float3(Shaft.x, -d, Shaft.z), Half + .25f, 99, true);
            // a little landing room at the station
            g.Carve(new float3(Shaft.x, -to + 1.2f, Shaft.z - 2.6f), 2.2f, 99, true);
        }

        static bool Built(int i) => Game.S.Has("lift_" + (i + 1));

        /// The built stop nearest a depth; 0 is the surface.
        public static float Nearest(float depth)
        {
            float best = 0;
            for (int i = 0; i < Stations.Length && Built(i); i++)
                if (Mathf.Abs(Stations[i] - depth) < Mathf.Abs(best - depth)) best = Stations[i];
            return best;
        }
        /// The way out from a depth: the deepest station at or a little above you, if one has been built. False means the
        /// surface is closer than any of them.
        public static bool WayUp(float depth, out Vector3 at)
        {
            float best = -1;
            if (I && I.gameObject.activeSelf)
                for (int i = 0; i < Stations.Length && Built(i); i++)
                    if (Stations[i] < depth + 14) best = Stations[i];
            at = new Vector3(Shaft.x, 1.3f - best, Shaft.z - 1.8f);
            return best > 0;
        }
        static bool InShaft(Vector3 p) => Mathf.Abs(p.x - Shaft.x) < 1.9f && Mathf.Abs(p.z - Shaft.z) < 1.9f;
        bool Here => Mathf.Abs(cageY + Nearest(Game.I.P.Depth)) < .05f;

        /// Between rides the cage runs to the stop nearest you. It waits if you're standing in the shaft in its way.
        void Wait()
        {
            var p = Game.I.P.transform.position;
            float to = -Nearest(Game.I.P.Depth), gap = Mathf.Abs(to - cageY);
            bool blocked = InShaft(p) && p.y < 1 && Mathf.Min(cageY, to) - 2 < p.y && p.y < Mathf.Max(cageY, to) + 3.2f;
            if (gap < .01f || blocked) return;
            float was = cageY;
            SetCage(Mathf.MoveTowards(cageY, to, Mathf.Max(5, gap * 1.6f) * Time.deltaTime));
            Turn(was - cageY);
            if (cageY == to && Vector3.Distance(cage.position, p) < 25) Sfx.Play("lift_stop", cage.position, .6f);
        }

        void Turn(float down)
        {
            float a = Mathf.Sign(down) * 360 * Time.deltaTime;
            if (wheel) wheel.Rotate(Vector3.right, a, Space.Self);
            if (drum) drum.Rotate(Vector3.right, -a * 1.9f, Space.Self);   // narrower than the wheel, and the cable leaves it on the other side
        }

        /// The cage is open at both ends, so you walk in from town and out to the dig. The bars come down for the ride.
        void Bars(float to)
        {
            open = to;
            float k = Mathf.SmoothStep(0, 1, open);
            foreach (var (t, shut, up) in bars) t.rotation = Quaternion.AngleAxis(up * k, Vector3.forward) * shut;
        }

        public static List<(string, float)> Stops()
        {
            var l = new List<(string, float)> { ("Surface  ·  Burrowbay", 0) };
            for (int i = 0; i < Stations.Length; i++)
                if (Built(i)) l.Add(($"{Stations[i]:0} m  ·  {(i == Stations.Length - 1 ? "The Heartstone's door" : Content.At(Stations[i]).name)}", Stations[i]));
            return l;
        }

        public static void Ride(float depth)
        {
            if (!I) return;
            var p = Game.I.P;
            // called from across the burrow: meet the cage at its stop, behind a blink
            if (Vector3.Distance(p.transform.position, I.cage.position) > 6)
            {
                Ui.Fade(() =>
                {
                    I.SetCage(-Nearest(p.Depth));
                    p.Place(I.cage.position + Vector3.up * .3f, 180);
                    Ride(depth);
                });
                return;
            }
            I.rideFrom = I.cageY;
            I.rideTo = -depth;
            I.rideLen = Mathf.Clamp(Mathf.Abs(I.rideTo - I.rideFrom) / 55f, 2.5f, 9);
            I.rideT = 0;
            I.riding = true;
            Game.I.Riding = true;
            p.Place(I.cage.position + Vector3.up * .3f, p.yaw);
            Sfx.Play("lift_start", null, .9f);
        }

        void SetCage(float y)
        {
            cageY = y;
            cage.position = new Vector3(Shaft.x, y + .02f, Shaft.z);
            if (cable)
            {
                float len = Mathf.Max(.2f, cable.position.y - (y + 3));
                cable.localScale = new Vector3(1, 1, len);
            }
        }

        void Update()
        {
            if (riding) Turn(rideFrom - rideTo);
            if (open != (riding ? 0 : 1)) Bars(Mathf.MoveTowards(open, riding ? 0 : 1, Time.deltaTime * 2.2f));
            Sfx.Loop("lift_loop", riding ? .6f : 0);
            if (!riding) { if (Game.I.Playing) Wait(); return; }
            rideT += Time.deltaTime;
            float k = Mathf.SmoothStep(0, 1, rideT / rideLen);
            float y = Mathf.Lerp(rideFrom, rideTo, k);
            SetCage(y);
            var p = Game.I.P;
            var at = cage.position + Vector3.up * .3f;
            p.cc.enabled = false;
            p.transform.position = new Vector3(at.x, at.y, at.z);
            p.cc.enabled = true;
            p.vel = Vector3.zero;
            p.ShakeAmt = Mathf.Max(p.ShakeAmt, .05f);
            if (rideT >= rideLen)
            {
                riding = false;
                Game.I.Riding = false;
                Sfx.Play("lift_stop", null, .9f);
                p.Place(cage.position + Vector3.up * .3f + Quaternion.Euler(0, p.yaw, 0) * Vector3.forward * .2f, p.yaw);
            }
        }
    }
}
