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
        Transform tower, cage, wheel, cable;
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
                if (t.name.StartsWith("Cable")) I.cable = t;
            }
            I.cageY = 0;
            I.gameObject.SetActive(false);
            // call buttons at the top and at every built station
            Interact.Add(() => I.cage.position + Vector3.up * 1.2f, 3.4f, () => "Ride the lift", () => Ui.Show("lift"), () => I.gameObject.activeSelf && !I.riding);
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

        public static List<(string, float)> Stops()
        {
            var l = new List<(string, float)> { ("Surface  ·  Burrowbay", 0) };
            for (int i = 0; i < Stations.Length; i++)
                if (Game.S.Has("lift_" + (i + 1))) l.Add(($"{Stations[i]:0} m  ·  {(i == Stations.Length - 1 ? "The Heartstone's door" : Content.At(Stations[i]).name)}", Stations[i]));
            return l;
        }

        public static void Ride(float depth)
        {
            if (!I) return;
            var p = Game.I.P;
            I.rideFrom = p.transform.position.y;
            I.rideTo = -depth;
            I.rideLen = Mathf.Clamp(Mathf.Abs(I.rideTo - I.rideFrom) / 55f, 2.5f, 9);
            I.rideT = 0;
            I.riding = true;
            Game.I.Riding = true;
            // snap into the cage
            I.SetCage(I.rideFrom - .02f);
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
            if (wheel && riding) wheel.Rotate(Vector3.right, (rideTo < rideFrom ? 1 : -1) * 360 * Time.deltaTime, Space.Self);
            Sfx.Loop("lift_loop", riding ? .6f : 0);
            if (!riding) return;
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
