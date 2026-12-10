using System;
using System.Collections.Generic;
using UnityEngine;

namespace BB
{
    /// Things you can walk up to and press E on: shopkeepers, the lift, gate sockets.
    public static class Interact
    {
        public class Spot
        {
            public Func<Vector3> At;
            public float Range = 3;
            public Func<string> Label;
            public Action Act;
            public Func<bool> On;   // null = always
        }
        static readonly List<Spot> spots = new List<Spot>();
        public static Spot Current { get; private set; }

        public static Spot Add(Func<Vector3> at, float range, Func<string> label, Action act, Func<bool> on = null)
        {
            var s = new Spot { At = at, Range = range, Label = label, Act = act, On = on };
            spots.Add(s);
            return s;
        }
        public static Spot Add(Vector3 at, float range, string label, Action act, Func<bool> on = null) => Add(() => at, range, () => label, act, on);
        public static void Remove(Spot s) => spots.Remove(s);
        public static void Clear() => spots.Clear();
        public static void Reset() => Current = null;

        public static void Check()
        {
            var g = Game.I;
            var cam = g.Cam.transform;
            Spot best = null;
            float bs = 1e9f;
            foreach (var s in spots)
            {
                if (s.On != null && !s.On()) continue;
                var p = s.At();
                var v = p - cam.position;
                float d = v.magnitude;
                if (d > s.Range) continue;
                float facing = Vector3.Dot(v.normalized, cam.forward);
                if (facing < .35f && d > 1.4f) continue;
                float score = d * (2 - facing);
                if (score < bs) { bs = score; best = s; }
            }
            Current = best;
            if (best != null && In.Interact) best.Act();
        }
    }
}
