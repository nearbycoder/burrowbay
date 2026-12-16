using System.Linq;
using Unity.Mathematics;
using UnityEngine;
using Random = UnityEngine.Random;

namespace BB
{
    /// You. Walks, jumps, scrambles up walls, flies, falls, overheats and digs.
    [DefaultExecutionOrder(10)]
    public class Player : MonoBehaviour
    {
        public static Player I;
        public CharacterController cc;
        public Camera cam;
        public Transform head;
        public Light lantern;
        public float yaw, pitch;
        public Vector3 vel;
        public bool grounded;
        public float hp = 100, heat, fuel;
        /// How far down the hole you are. Only the lot has one: wading into the sea doesn't count.
        public float Depth { get { var p = transform.position; return p.y < 0 && (p.y < -5 || Vox.InLot(p)) ? -p.y : 0; } }
        public bool Flying { get; private set; }
        public bool Climbing { get; private set; }     // on a rope ladder
        public bool Scrambling { get; private set; }   // hauling yourself up a dug wall
        public bool Sliding { get; private set; }      // leaning on one to slow a fall
        public bool Pounding { get; private set; }     // slamming down with Spring Boots
        public bool Ducked { get; private set; }
        public float Pace { get; private set; }        // how fast you're really moving over the ground
        public bool Digging { get; private set; }
        public float DigAmount;              // 0…1, how hard the tool is working (for sound and the viewmodel)
        public Vector3 DigPoint;
        public bool DigHit;
        public string DigSound = "sand";
        public event System.Action<Ground.Dug, Vector3> OnDig;
        public event System.Action<float> OnLand;

        float fallFrom, digT, stepT, climbT, gritT, bob, bobAmt, coyote, jumpT, hurtT, heatHurtT;
        bool wasGrounded = true, dry, duckWas;
        public float ShakeAmt;

        const float Tall = 1.75f, Short = 1.15f, Eye = 1.58f, LowEye = 1.02f;
        const float SlideSpeed = 7, Terminal = 55;

        void Awake()
        {
            I = this;
            cc = GetComponent<CharacterController>();
        }

        public void Place(Vector3 p, float yawDeg)
        {
            if (OutsideWorld(p)) { ReturnToBoardwalk(); return; }
            Reposition(p);
            yaw = yawDeg; pitch = 0; vel = Vector3.zero;
            fallFrom = p.y;
            grounded = wasGrounded = false;
            Flying = Scrambling = Sliding = Pounding = dry = catching = false;
            coyote = jumpT = digT = grip = browT = stuck = hop = lag = dip = dipV = 0;
            peak = p.y;
            if (cc.height < Tall) Stand(Tall);
        }

        // The shore slopes to -3.5 m. Only Lot 9 has tunnels below it.
        static bool OutsideWorld(Vector3 p) => !math.all(math.isfinite((float3)p)) ||
            p.y < -Vox.Bottom - Vox.Size || p.y < -5 && !Vox.InLot(p);

        void ReturnToBoardwalk()
        {
            Place(new Vector3(0, Town.Deck + .1f, 26), 180);
            Ui.Toast("Your tunnel was blocked. You're back on the boardwalk with your pack.", "gear_pack");
        }

        /// How far the beach goes. Get in over your head and the tide brings you back; past the dunes there's nothing to see.
        void Shore()
        {
            var p = transform.position;
            if (Vox.InLot(p)) return;
            var stay = new Vector3(Mathf.Clamp(p.x, -84, 84), p.y, Mathf.Min(p.z, 94));
            if (stay != p) Reposition(stay);
            if (p.y > -1.6f || Time.unscaledTime < tide) return;
            tide = Time.unscaledTime + 2;
            Sfx.Play("wave_wash", null, .8f);
            Ui.Fade(() =>
            {
                var now = transform.position;
                if (Vox.InLot(now) || now.y > -1.2f) return;   // something else got you out first
                Place(new Vector3(now.x, Town.Beach(now.x, -21) + .1f, -21), 0);
                Ui.Toast("The tide carried you back to the beach.", "lot9");
            });
        }
        float tide;

        void Reposition(Vector3 p)
        {
            cc.enabled = false;
            transform.position = p;
            cc.enabled = true;
        }

        void Update()
        {
            if (!Game.I || !Game.I.Playing) return;
            if (Ui.Paused || Game.I.Riding)
            {
                Digging = DigHit = false;
                DigAmount = 0;
                return;
            }
            float dt = Time.deltaTime;
            Look(dt);
            Move(dt);
            bool wasDigging = Digging;
            Dig(dt);
            // the spinning heads wind up and down
            if (Digging != wasDigging && Content.Heads.FirstOrDefault(h => h.id == S.head)?.dig is "drill" or "lance" or "quake")
                Sfx.Play(Digging ? "tool_spinup" : "tool_spindown", transform.position, .4f, 1, .15f);
            Body(dt);
            Feel(dt);
        }

        // Sample inside the capsule, and only count rock that's properly round it: a stray speck or a rough edge is the
        // controller's job, and calling it solid would stop you dead at a wall nobody can see.
        bool Embedded(Vector3 at)
        {
            if (!Vox.InLot(at) && at.y >= 0) return false;
            bool Rock(float y)
            {
                var p = at + Vector3.up * y;
                return Vox.Valid(Vox.ChunkOf(p)) && Ground.I.Density(p) > .04f;
            }
            return Rock(Vox.Size) || Rock(cc.center.y) || Rock(cc.height - cc.radius);
        }

        // A loaded position can already be in solid rock, e.g. when a save lost its terrain file.
        // Don't mistake ungenerated chunks for air or keep falling if there's no opening overhead.
        void Unstick(Vector3 at)
        {
            for (float up = Vox.Size; up <= 14; up += Vox.Size)
            {
                var p = at + Vector3.up * up;
                if (Embedded(p) || Ground.I.Solid(p)) continue;
                Reposition(p);
                vel = Vector3.zero;
                fallFrom = p.y;
                return;
            }
            ReturnToBoardwalk();
        }

        CollisionFlags MoveCapsule(Vector3 step)
        {
            // Keep even a low-frame-rate fall from skipping a whole layer of samples. If the controller
            // misses a freshly cut face, stop at the last clear position before crossing into the rock.
            int count = Mathf.Max(1, Mathf.CeilToInt(step.magnitude / Vox.Size));
            var part = step / count;
            var flags = CollisionFlags.None;
            for (int i = 0; i < count; i++)
            {
                var from = transform.position;
                flags = cc.Move(part);
                if (!Embedded(transform.position)) continue;
                Reposition(from);
                return flags | (part.y < 0 ? CollisionFlags.Below : part.y > 0 ? CollisionFlags.Above : CollisionFlags.Sides);
            }
            return flags;
        }

        // ---------------------------------------------------------------- looking
        void Look(float dt)
        {
            var l = In.Look;
            yaw += l.x;
            pitch = Mathf.Clamp(pitch - l.y, -88, 88);
            transform.rotation = Quaternion.Euler(0, yaw, 0);
            head.localRotation = Quaternion.Euler(pitch, 0, 0);
        }

        // ---------------------------------------------------------------- moving
        // The wall you're on and how far off it you are, how long a climb has been blocked, and a hop onto a ledge and the way it goes.
        Vector3 wall, hold, hopDir;
        float wallGap, grip, peak, stuck, hop;

        void Move(float dt)
        {
            float depth = Depth, gravity = 22 * Stats.Gravity;
            var m = In.Move;
            bool pressed = In.JumpDown, duck = In.Crouch;
            jumpT = pressed ? .13f : jumpT - dt;        // a jump pressed just before landing still counts
            coyote = grounded ? .12f : coyote - dt;     // and so does one just after walking off an edge
            var push = transform.TransformDirection(new Vector3(m.x, 0, m.y));
            Duck(duck, push, dt);
            float speed = Stats.Speed(depth) * (Ducked ? .55f : In.Sprint ? 1.45f : 1);
            if (Game.I.Weight > 0) speed *= 1 - Game.I.Weight * .08f;   // a full pack slows you a touch
            var want = push * speed;
            float accel = grounded ? 14 : Flying ? 6 : 3.6f;
            vel.x = Mathf.MoveTowards(vel.x, want.x, accel * speed * dt);
            vel.z = Mathf.MoveTowards(vel.z, want.z, accel * speed * dt);

            Climbing = Ladder.Near(transform.position, out _);
            bool wasFlying = Flying, jumped = false;
            Flying = Scrambling = Sliding = false;
            if (Climbing)
            {
                // on a rope ladder: up and down with look direction and move, faster when you run, and a quick slide down
                float rung = In.Sprint ? 6.2f : 4.4f;
                float up = m.y * (pitch < 35 ? 1 : -1) * rung + (In.Jump ? rung : 0) - (duck ? 8 : 0);
                vel.y = Mathf.MoveTowards(vel.y, Mathf.Clamp(up, -8, rung), 45 * dt);
                vel.x = want.x * .45f; vel.z = want.z * .45f;
                fallFrom = transform.position.y;
                Pounding = false;
                if (Mathf.Abs(vel.y) > .8f && (climbT -= dt * Mathf.Abs(vel.y) / 4.4f) <= 0) { climbT = .34f; Sfx.Play("climb", transform.position, .45f); }
            }
            else
            {
                // still holding jump and pushing into a wall when your boots touch down: up you go again
                bool again = grounded && In.Jump && want.sqrMagnitude > 1 && Wall(want, .42f, out wall, out wallGap) && Vector3.Dot(want.normalized, Flat(wall)) < -.3f;
                if (jumpT > 0 && coyote > 0 || again)
                {
                    vel.y = Mathf.Sqrt(2 * gravity * Stats.Jump);
                    coyote = jumpT = 0;
                    jumped = true;
                    Sfx.Play("jump", transform.position, .5f);
                }
                if (duck && !duckWas && !grounded && !Pounding && Stats.Perk("boots", 5) && Drop(2.2f)) Pound();
                bool held = In.Jump && !grounded && !jumped && !Pounding;
                grip -= dt;
                bool near = !grounded && !Pounding && Wall(want, held && grip > 0 ? 1.15f : .42f, out wall, out wallGap);
                if (held && Lit(wasFlying, pressed)) Fly(dt);
                else if (held && near && vel.y < Stats.Climb + 1.5f) Scramble(want, gravity, dt);
                else
                {
                    // leaning into a wall turns a fall into a slide
                    Sliding = near && vel.y < -SlideSpeed && Vector3.Dot(want, Flat(wall)) < -speed * .35f;
                    if (Sliding) { vel.y = Mathf.MoveTowards(vel.y, -SlideSpeed, 75 * dt); Grit(Flat(wall), dt); }
                    else if (Pounding) vel.y = Mathf.MoveTowards(vel.y, -46, 150 * dt);
                    else if (Catch()) Fly(dt, -5);
                    else vel.y = Mathf.Max(vel.y - gravity * dt, -Terminal);
                }
            }
            duckWas = duck;
            if (Flying && !wasFlying) Sfx.Play("jetpack_start", transform.position, .55f, 1, .3f);
            Sfx.Loop("jetpack_loop", Flying ? .55f : 0, transform.position, .9f + Mathf.Clamp01(vel.y / 14) * .3f);

            // mantle: walking into a ledge a little above you climbs onto it, unless you're busy digging it away
            if (!Climbing && !(Digging && DigHit) && want.sqrMagnitude > speed * speed * .2f && vel.y < 2.5f && Ledge(want.normalized, out float top))
                vel.y = Mathf.Max(vel.y, Mathf.Sqrt(2 * gravity * (top + .16f)));
            if ((hop -= dt) > 0 && !grounded) { vel.x = hopDir.x * 3.2f; vel.z = hopDir.z * 3.2f; }

            var step = vel * dt;
            step.y = Mathf.Max(step.y, -2.5f);
            var at = transform.position;
            var margin = new Vector3(cc.radius, cc.skinWidth, cc.radius);
            if (!Ground.I.Ready(Vector3.Min(at, at + step) - margin,
                                Vector3.Max(at, at + step) + margin + Vector3.up * (cc.height + cc.stepOffset)))
            {
                vel.y = Mathf.Max(vel.y, -4);
                return;
            }
            if (Embedded(at)) { Unstick(at); return; }
            float fell = -vel.y;
            var flags = MoveCapsule(step);
            grounded = (flags & CollisionFlags.Below) != 0;
            // Walking down a slope or digging away the floor keeps your boots on the ground instead of a string of tiny falls.
            if (!grounded && wasGrounded && !jumped && !Climbing && vel.y <= 0 && Floor(.45f, out float gap))
                grounded = (MoveCapsule(Vector3.down * (gap + .03f)) & CollisionFlags.Below) != 0;
            var moved = transform.position - at;
            Pace = new Vector2(moved.x, moved.z).magnitude / Mathf.Max(dt, 1e-4f);
            Haul(dt);
            if ((flags & CollisionFlags.Above) != 0 && vel.y > 0 && !Scrambling) vel.y = 0;   // a climb slides round what it bumps into
            if (grounded)
            {
                if (!wasGrounded) Land(fell);
                else lag -= moved.y;   // steps and dips under your boots: the camera follows smoothly (see Feel)
                vel.y = -2;
                fallFrom = transform.position.y;
                hop = 0;
            }
            else
            {
                if (wasGrounded && !jumped && vel.y < 0) vel.y = 0;   // stepping off an edge starts a fall from rest
                if (transform.position.y > fallFrom) fallFrom = transform.position.y;
            }
            wasGrounded = grounded;
            // the jetpack's tank fills whenever it's off: in a second up top, in a few on solid ground, slowly on a wall
            if (!Flying && fuel < Stats.Fuel) fuel = Mathf.Min(Stats.Fuel, fuel + dt * Stats.Fuel * (Depth < 1 ? 1 : grounded ? .3f : .08f));

            // footsteps
            bobAmt = Mathf.MoveTowards(bobAmt, grounded ? Mathf.Clamp01(Pace / 5) : 0, dt * 6);
            if (grounded && Pace > .5f)
            {
                stepT -= dt * Pace / 2.2f;
                bob += dt * Pace * 1.6f;
                if (stepT <= 0)
                {
                    stepT = 1;
                    Sfx.Play(StepSound(), transform.position, Ducked ? .18f : .32f, Random.Range(.9f, 1.1f));
                }
            }
            if (OutsideWorld(transform.position)) ReturnToBoardwalk(); else Shore();
        }

        /// You're as tall as there's room for. Crouching makes you short, and a ceiling that's a little too low dips your head
        /// just enough to get under it, so a passage you can see through is one you can walk through.
        void Duck(bool want, Vector3 push, float dt)
        {
            bool down = want && !Climbing && (grounded || Ducked);
            float h = cc.height;
            if (down) h = Short;
            else
            {
                float room = Headroom(push);
                // hauling or flying up into a bulge is for the climb to sort out
                h = room > h ? Mathf.Min(room, h + 7 * dt) : Scrambling || Flying || Climbing ? h : room;
            }
            if (h != cc.height) Stand(h);
            float eye = Mathf.Lerp(LowEye, Eye, Mathf.InverseLerp(Short, Tall, cc.height)), now = head.localPosition.y;
            head.localPosition = new Vector3(0, Mathf.Lerp(now, eye, 1 - Mathf.Exp(-dt * (down ? 16 : eye < now ? 30 : 12))), 0);
        }
        void Stand(float height)
        {
            Ducked = height < Short + .15f;
            cc.height = height;
            cc.center = new Vector3(0, height / 2, 0);
            if (height >= Tall && !Game.I.Playing) head.localPosition = new Vector3(0, Eye, 0);
        }

        /// How tall you can be, right here and a step further the way you're going.
        float Headroom(Vector3 push)
        {
            const float gap = .05f;   // what the controller keeps clear above you
            int mask = Game.I.GroundMask;
            var p = transform.position;
            float r = cc.radius * .9f, room = Tall;
            var chest = Vector3.up * (Short - r);
            if (Physics.SphereCast(p + chest, r, Vector3.up, out var h, Tall - Short + gap, mask, QueryTriggerInteraction.Ignore)) room = Short + h.distance - gap;
            if (push.sqrMagnitude > .04f && grounded)
                for (float ahead = .2f; ahead < .5f; ahead += .22f)
                {
                    var q = p + push.normalized * ahead;
                    if (Physics.CheckSphere(q + chest, r, mask, QueryTriggerInteraction.Ignore)) break;   // a wall, not a ceiling
                    if (!Physics.SphereCast(q + chest, r, Vector3.up, out h, Tall - Short + gap, mask, QueryTriggerInteraction.Ignore)) continue;
                    // going up a step leaves that much less
                    float step = Physics.Raycast(q + chest, Vector3.down, out var f, Short, mask | 1 << Gates.Layer, QueryTriggerInteraction.Ignore) ? Mathf.Clamp(f.point.y - p.y, 0, cc.stepOffset) : 0;
                    room = Mathf.Min(room, Short + h.distance - gap - step);
                }
            return Mathf.Clamp(room, Short, Tall);
        }

        // ---------------------------------------------------------------- walls
        static Vector3 Flat(Vector3 v) { v.y = 0; return v.normalized; }

        /// The dug wall within `reach` of you, if there is one: the way you're pushing first, then whichever is closest.
        /// Only Lot 9 itself can be climbed, not the town.
        bool Wall(Vector3 want, float reach, out Vector3 normal, out float gap)
        {
            normal = default; gap = 0;
            var p = transform.position;
            if (p.y > .4f || !Vox.InLot(p)) return false;
            var push = want.sqrMagnitude > .5f ? want.normalized : Vector3.zero;
            float best = 99;
            for (int i = 0; i < 8; i++)
            {
                var d = Quaternion.Euler(0, yaw + i * 45, 0) * Vector3.forward;
                for (int k = 0; k < 2; k++)
                {
                    if (!Physics.Raycast(p + Vector3.up * (k == 0 ? .3f : cc.height * .7f), d, out var h, cc.radius + reach, Game.I.GroundMask, QueryTriggerInteraction.Ignore)) continue;
                    if (Mathf.Abs(h.normal.y) > .85f || h.collider.transform.parent != Ground.I.transform) continue;
                    float score = h.distance - Vector3.Dot(d, push) * .5f - (Scrambling || grip > 0 ? Vector3.Dot(h.normal, hold) * .3f : 0);
                    if (score >= best) continue;
                    best = score;
                    normal = h.normal;
                    gap = Mathf.Max(0, h.distance - cc.radius);
                }
            }
            return best < 99;
        }

        /// Hold jump against a wall and you haul yourself up it, so there's always a way out of a hole you dug. You follow
        /// the rock: out around a bulge, back in above it.
        void Scramble(Vector3 want, float gravity, float dt)
        {
            Scrambling = true;
            Pounding = false;
            fallFrom = transform.position.y;
            hold = grip > 0 ? Vector3.Slerp(hold, wall, 1 - Mathf.Exp(-dt * 12)) : wall;
            grip = .4f;
            browT -= dt;
            var n = Flat(hold);
            var up = Vector3.ProjectOnPlane(Vector3.up, browT > 0 && !Ceiling ? brow : hold);   // round a bulge, but straight through a ceiling
            up = up.sqrMagnitude > .05f ? up.normalized : Vector3.up;
            float climb = Stats.Climb;
            vel.y = Mathf.MoveTowards(vel.y, climb * Mathf.Max(.5f, up.y), (vel.y < 0 ? 60 : 30) * dt);
            var side = new Vector3(up.x, 0, up.z) * climb + Vector3.ProjectOnPlane(want, n) * .6f;
            if (browT <= 0 || Ceiling) side -= n * Mathf.Clamp(wallGap * 7, .7f, 4);   // pull in close, unless your head is under a bulge
            vel.x = Mathf.MoveTowards(vel.x, side.x, 40 * dt);
            vel.z = Mathf.MoveTowards(vel.z, side.z, 40 * dt);
            if (Ledge(-n, out float top))
            {
                vel.y = Mathf.Max(vel.y, Mathf.Sqrt(2 * gravity * (top + .16f)));
                hop = .45f; hopDir = -n;
            }
            if ((climbT -= dt * climb / 2.6f) <= 0)
            {
                climbT = .34f;
                Sfx.Play(StepSound(), transform.position, .4f, Random.Range(.75f, .9f));
                if (Settings.Bob) dipV -= .5f;   // each pull, felt
            }
            Grit(n, dt * .5f);
        }

        // the underside of whatever your head last touched
        Vector3 brow;
        float browT;
        bool Ceiling => browT > 0 && brow.y < -.6f;
        void OnControllerColliderHit(ControllerColliderHit hit)
        {
            if (!Scrambling || hit.normal.y > -.12f) return;
            brow = browT > 0 ? Vector3.Slerp(brow, hit.normal, .5f) : hit.normal;
            browT = .12f;
        }

        /// A climb that isn't getting any higher is under a ceiling: knock the way clear and carry on up.
        void Haul(float dt)
        {
            float y = transform.position.y;
            if (!In.Jump || grip <= 0 || grounded || Flying || Climbing) { peak = y; stuck = 0; return; }
            if (y > peak + .02f) { peak = y; stuck = 0; return; }
            if ((stuck += dt) < (Ceiling ? .1f : .24f)) return;
            stuck = 0;
            var c = transform.position + Vector3.up * (cc.height + .1f);
            var res = Ground.I.Carve(c, .75f, Stats.Tier);
            if (res.Removed > 0) Game.I.Dug(res, c, .75f);
        }

        void Grit(Vector3 n, float dt)
        {
            if ((gritT -= dt) > 0) return;
            gritT = .06f;
            var st = Content.At(Depth);
            Vfx.Debris(transform.position + Vector3.up * (Sliding ? 1.2f : .4f) - n * cc.radius, Color.Lerp(st.a, st.b, Random.value), 2, .25f);
            if (Sliding) Sfx.Play("dig_" + st.dig, transform.position, .22f, Random.Range(.6f, .75f), .11f);
        }

        // ---------------------------------------------------------------- jetpack and boots
        /// The jetpack lights as a jump tops out and burns until you let go. Run it dry and it waits for a third of a tank,
        /// or a fresh press, instead of coughing on every drop.
        bool Lit(bool was, bool pressed)
        {
            if (!Stats.Jetpack) return false;
            if (fuel <= 0) { if (was) Sfx.Play("jetpack_empty", transform.position, .7f); dry = true; return false; }
            if (dry && (fuel > Stats.Fuel * .35f || pressed && fuel > .4f)) dry = false;
            return !dry && (was || vel.y < 2.5f);
        }
        void Fly(float dt, float to = 0)
        {
            Flying = true;
            bool burn = to == 0 && In.Sprint && Stats.Perk("jetpack", 10);
            if (to == 0) to = Stats.FlySpeed * (burn ? 2 : 1);
            vel.y = Mathf.MoveTowards(vel.y, to, (vel.y < 0 ? Brake : burn ? 44 : 22) * dt);
            fuel = Mathf.Max(0, fuel - dt * (burn ? 1.4f : 1));
            fallFrom = transform.position.y;
        }
        const float Brake = 48;
        /// Soft Landing: fires on its own when the ground is close enough that braking has to start now, and lets go again
        /// once you're slow.
        bool catching;
        bool Catch()
        {
            if (catching) return catching = fuel > 0 && vel.y < -5.1f;
            if (!Stats.Perk("jetpack", 5) || fuel <= .05f || dry || vel.y > -Mathf.Min(13, Stats.SafeFall - 1)) return false;
            return catching = !Drop(vel.y * vel.y / (2 * (Brake - 8)) + 1.5f);
        }

        void Pound()
        {
            Pounding = true;
            vel.x = vel.z = 0;
            vel.y = Mathf.Min(vel.y, 2);
            Sfx.Play("recall_whoosh", transform.position, .35f, 1.5f);
        }
        void Slam(float speed)
        {
            Pounding = false;
            float k = Mathf.InverseLerp(8, 46, speed), r = Stats.DigRadius * (1 + .55f * k) + .25f;
            var c = transform.position + Vector3.down * (r * .3f);
            var res = Ground.I.Carve(c, r, Stats.Tier);
            OnDig?.Invoke(res, c);
            Game.I.Dug(res, c, r);
            Vfx.Debris(transform.position + Vector3.up * .2f, Content.At(Depth).a, 26, r);
            Sfx.Play("explosion", transform.position, .35f + k * .4f, 1.35f - k * .3f);
            ShakeAmt = Mathf.Max(ShakeAmt, .35f + k * .45f);
            In.Rumble(.8f, .4f, .3f);
        }

        // ---------------------------------------------------------------- ledges and landings
        /// Solid ground within `reach` under your boots.
        bool Floor(float reach, out float gap)
        {
            gap = 0;
            var p = transform.position + Vector3.up * (cc.radius + .1f);
            if (!Physics.SphereCast(p, cc.radius * .9f, Vector3.down, out var h, reach + .1f + cc.radius * .1f, Game.I.GroundMask | 1 << Gates.Layer, QueryTriggerInteraction.Ignore) || h.normal.y < .5f) return false;
            gap = Mathf.Max(0, h.distance - .1f - cc.radius * .1f);
            return true;
        }
        /// At least this much air below.
        bool Drop(float height) => !Physics.Raycast(transform.position + Vector3.up * .1f, Vector3.down, height + .1f, Game.I.GroundMask | 1 << Gates.Layer, QueryTriggerInteraction.Ignore);

        bool Ledge(Vector3 dir, out float height)
        {
            height = 0;
            int mask = Game.I.GroundMask;
            var p = transform.position;
            var origin = p + Vector3.up * 2.1f + dir * (cc.radius + .32f);
            if (Vox.InLot(origin) && Vox.Valid(Vox.ChunkOf(origin)) && Ground.I.Solid(origin)) return false;   // a wall, not a ledge
            if (!Physics.Raycast(origin, Vector3.down, out var h, 2.1f, mask, QueryTriggerInteraction.Ignore) || h.normal.y < .55f) return false;
            height = h.point.y - p.y;
            if (height < .4f || height > 1.8f) return false;
            // room to stand on it
            return !Physics.CheckCapsule(h.point + Vector3.up * (cc.radius + .08f), h.point + Vector3.up * (cc.height - cc.radius), cc.radius * .85f, mask, QueryTriggerInteraction.Ignore);
        }

        string StepSound()
        {
            var p = transform.position;
            if (p.y > -.3f && (Mathf.Abs(p.x) > 17 || Mathf.Abs(p.z) > 17) && p.z > 20) return "step_wood";
            var st = Content.At(Depth);
            return st.n <= 3 ? "step_sand" : st.n == 8 ? "step_crystal" : "step_stone";
        }

        /// What hurts is how fast you hit. Sand is soft, Spring Boots soak up more, and no fall alone takes you from healthy to out.
        void Land(float speed)
        {
            OnLand?.Invoke(fallFrom - transform.position.y);
            if (Settings.Bob) dipV -= Mathf.Clamp((speed - 2.5f) * .11f, 0, 2.1f);
            if (Pounding) { Slam(speed); return; }
            float dmg = Mathf.Min(85, (speed - Stats.SafeFall) * 3) * Stats.FallMul * (Depth < 40 ? .5f : 1);
            if (dmg > 1)
            {
                Hurt(dmg, "fall");
                Sfx.Play("land_hard", transform.position, .9f);
                ShakeAmt = Mathf.Min(1, .25f + dmg / 60);
                In.Rumble(.6f, .3f, .25f);
            }
            else if (speed > 6.5f) Sfx.Play("land_soft", transform.position, Mathf.Clamp(speed / 22, .3f, .7f));
            if (speed > 9) Vfx.Debris(transform.position + Vector3.up * .1f, Content.At(Depth).a, Mathf.RoundToInt(speed * .5f), .5f);
        }

        // ---------------------------------------------------------------- digging
        int chain;              // bites in a row while you hold the button
        float restT, deniedT, wind;
        public float Wind => wind;                          // how far the Motor has wound up, 0–1
        public bool Denied => deniedT > 0;                  // the last bite bounced off
        public bool Aiming { get; private set; }            // there's ground in reach, dug or not

        void Dig(float dt)
        {
            Digging = In.Fire && !Game.I.Busy;
            DigHit = false;
            DigAmount = Mathf.MoveTowards(DigAmount, 0, dt * 4);
            // Cool down between clicks as well as while holding. Idle time never banks extra scoops.
            digT -= dt;
            deniedT -= dt;
            if (Digging) restT = .5f; else if ((restT -= dt) <= 0) chain = 0;
            wind = Mathf.MoveTowards(wind, Digging ? 1 : 0, dt * (Digging ? .34f : restT > 0 ? 0 : 1));
            var ray = new Ray(cam.transform.position, head.forward);
            Aiming = Aim(ray, out var at, out bool rock);
            Preview(ray, at, rock, dt);
            if (!Digging || !Aiming)
            {
                digT = Mathf.Max(0, digT);
                if (Digging) DigAmount = Mathf.MoveTowards(DigAmount, .4f, dt * 4);
                return;
            }
            DigHit = true;
            DigPoint = at;
            float depth = Mathf.Max(0, -at.y);
            int hard = Content.Hardness(depth);
            float interval = 1f / Stats.DigRate(depth, hard, wind);
            DigAmount = Mathf.MoveTowards(DigAmount, 1, dt * 6);
            DigSound = Content.At(depth).dig;
            // a slow frame (or a fast clock) can owe more than one bite
            for (int bite = 0; bite < 3 && digT <= 0; bite++)
            {
                digT += interval;
                Bite(ray, at);
                if (bite == 0 && !Aim(ray, out at, out _)) break;
            }
            if (digT < 0) digT = 0;
        }

        /// What the next bite lands on: the ground under the crosshair or, looking down over the edge of your own hole, the
        /// ground you're standing on. `rock` is false for anything that can't be dug at all.
        bool Aim(Ray ray, out Vector3 at, out bool rock)
        {
            bool hit = Physics.Raycast(ray, out var h, Stats.Reach, Game.I.GroundMask, QueryTriggerInteraction.Ignore);
            at = h.point;
            rock = hit && h.collider.transform.parent == Ground.I.transform && Vox.InLot(at);
            if (pitch <= 58 || !Below(out var boots)) return hit;
            var off = at - boots;
            if (hit && off.y > -1.5f && off.x * off.x + off.z * off.z < 2.6f) return true;
            at = boots;
            return rock = Vox.InLot(boots) && boots.y < .5f;
        }
        /// The ground you're on, or about to land on.
        bool Below(out Vector3 boots)
        {
            boots = transform.position;
            if (grounded) return true;
            if (!Physics.Raycast(boots + Vector3.up * .2f, Vector3.down, out var h, 1.2f, Game.I.GroundMask, QueryTriggerInteraction.Ignore)) return false;
            boots.y = h.point.y;
            return true;
        }

        /// A head fresh from Dex's: its first bite is a huge one, so you feel what you paid for.
        public bool Debut;
        /// One bite, with whatever the head on the gun does that the others don't.
        void Bite(Ray ray, Vector3 at)
        {
            string head = S.head;
            float r = Stats.DigRadius;
            chain++;
            if (Random.value < Stats.DoubleTap) r *= 1.6f;
            else if (head == "spade" && chain % 4 == 0) r *= 1.4f;                 // Heave
            bool blast = head == "quake" && chain % 10 == 0 || Debut;              // Aftershock, and the first bite with a new head
            if (blast) r *= 1.6f;
            r = Mathf.Min(r, MaxBite);
            var c = Scoop(ray, at, r, out var sweep);
            Cut(c, r, sweep, blast ? 2.5f : 0);
            if (deniedT <= 0) Debut = false;
            if (head == "pick" && Random.value < .3f) Cut(c + ray.direction * (r * 1.15f), r * .85f, default, 0);   // Shatter
            if (!blast) return;
            Sfx.Play("explosion", c, .5f, 1.25f, .1f);
            ShakeAmt = Mathf.Max(ShakeAmt, .45f);
            In.Rumble(.7f, .4f, .2f);
        }
        public const float MaxBite = 4.4f;   // beyond this a single bite rebuilds more ground than a frame can hold

        /// Where a bite lands: a bowl as wide as the head, its middle just under the surface. Any deeper and the walls come
        /// out ridged and a whole layer goes by in a few bites.
        Vector3 Scoop(Ray ray, Vector3 at, float r, out Vector3 sweep)
        {
            const float Into = .14f;
            var c = at + ray.direction * (r * Into);
            var to = S.head == "auger" ? c + ray.direction * (r * (1 + Into) * .7f) : c;   // Bore
            // Looking down at the ground by your boots takes the ground under them as well, so you sink as you dig instead
            // of being left standing on the rim of a hole. These are shallow and wide: you go down with the floor, a step at
            // a time, rather than dropping into one pit after another.
            if (pitch > 58 && Below(out var boots))
            {
                float sink = S.head is "auger" or "lance" or "quake" ? .85f : .62f;   // the part of its radius you go down by
                c = boots + Vector3.up * (r * (1 - sink));
                if (at.y < boots.y + .1f) to = at + Vector3.up * (r * (1 - sink));
            }
            // Into a wall, or down a ramp, a small head would only cut a porthole. Stretch the bite from your boots to just
            // over your helmet so what you dig is a passage you can walk into.
            else if (grounded && pitch > -38 && to == c)
            {
                float feet = transform.position.y;
                float lo = Mathf.Min(c.y, feet + r + .03f), hi = Mathf.Max(c.y, feet + Tall + .18f - r);
                if (hi > lo) { c.y = lo; to = new Vector3(c.x, hi, c.z); }
            }
            sweep = to - c;
            return c;
        }

        void Cut(Vector3 c, float r, Vector3 sweep, float rip)
        {
            var res = Ground.I.Carve(c, r, Stats.Tier, sweep: sweep);
            if (res.Removed < 3 && (res.TooHard || res.Sealed)) { deniedT = .18f; punch = Mathf.Max(punch, .9f * Settings.Shake); }
            else if (res.Removed > 0)
            {
                punch = Mathf.Max(punch, .35f * Settings.Shake);
                if (Stats.Perk("coolant", 10)) heat = Mathf.Max(0, heat - Stats.HeatMax * .012f);
            }
            OnDig?.Invoke(res, c);
            Game.I.Dug(res, c, r, sweep, rip);
        }

        // The outline on the rock shows exactly what the next bite takes, and turns red where this head can't cut.
        static readonly int AimId = Shader.PropertyToID("_BB_Aim"), AimSweepId = Shader.PropertyToID("_BB_AimSweep"), AimColorId = Shader.PropertyToID("_BB_AimColor");
        float aimAmt;
        void Preview(Ray ray, Vector3 spot, bool rock, float dt)
        {
            bool ground = Aiming && rock;
            aimAmt = Mathf.MoveTowards(aimAmt, ground && Settings.Outline && !Game.I.Busy ? 1 : 0, dt * 7);
            if (ground)
            {
                float r = Mathf.Min(Stats.DigRadius, MaxBite);
                var c = Scoop(ray, spot, r, out var sweep);
                Shader.SetGlobalVector(AimId, new Vector4(c.x, c.y, c.z, r));
                Shader.SetGlobalVector(AimSweepId, sweep);
                var at = spot + ray.direction * .2f;
                bool bar = Gates.SealedAt(at), hard = Content.Hardness(-at.y) > Stats.Tier;
                var col = bar ? new Color(.35f, .9f, 1) : hard ? new Color(1, .22f, .12f) : new Color(1, .93f, .75f);
                Shader.SetGlobalColor(AimColorId, new Color(col.r, col.g, col.b, aimAmt * (hard || bar ? 1 : Digging ? .5f : .75f)));
            }
            else if (aimAmt <= 0) Shader.SetGlobalColor(AimColorId, Color.clear);
        }

        // ---------------------------------------------------------------- body: heat and health
        State S => Game.S;
        void Body(float dt)
        {
            float depth = Depth;
            var st = Content.At(depth);
            float hpMax = Stats.Hp(depth), heatMax = Stats.HeatMax;
            float gain = depth > 5 ? st.heat * Stats.HeatGain(depth) : -30;
            if (Game.I.NearLava(transform.position) && !Stats.Perk("coolant", 5)) gain += 18 * Stats.HeatGain(depth);
            if (Game.I.CoolT > 0) gain = Mathf.Min(gain, -40);
            if (gain > 0) heat += gain * dt;
            else heat = Mathf.Max(0, heat + (gain < 0 ? gain : -6) * dt);
            heat = Mathf.Min(heat, heatMax * 1.05f);
            if (heat >= heatMax)
            {
                heatHurtT -= dt;
                if (heatHurtT <= 0) { heatHurtT = .5f; Hurt(6 + depth * .012f, "heat"); }
            }
            if (depth < 1) hp = Mathf.Min(hpMax, hp + dt * 25);
            else hp = Mathf.Min(hpMax, hp + dt * (hurtT < -4 && Stats.Perk("hull", 5) ? hpMax * .08f : .4f));
            hurtT -= dt;
        }

        public void Hurt(float amount, string why)
        {
            if (Game.I.God) return;
            if (Stats.Perk("hull", 10)) amount *= .5f;
            hp -= amount;
            hurtT = 0;
            Sfx.Play("hurt", transform.position, .7f);
            Game.I.Flash(new Color(1, .1f, .1f, Mathf.Clamp01(amount / 40) * .5f + .15f));
            if (hp <= 0)
            {
                if (Stats.SecondWind > 0 && !Game.I.WindUsed)
                {
                    Game.I.WindUsed = true;
                    hp = Stats.Hp(Depth) * .3f;
                    Ui.Toast("Second Wind!", "charm_wind");
                    return;
                }
                Game.I.Blackout(why);
            }
        }

        // ---------------------------------------------------------------- camera feel
        const float LampStep = 1.6f;
        float near = 1;
        public float LampDim => Mathf.Pow(near, 1.7f);   // light gets stronger with nearly the square of how close it is
        Vector3 shakeOff;
        float lag, dip, dipV, tilt, punch;   // steps still to catch up with, the knees' give on a landing, the lean of a strafe, the tool's kick
        void Feel(float dt)
        {
            ShakeAmt = Mathf.MoveTowards(ShakeAmt, 0, dt * 2.5f);
            float s = ShakeAmt * ShakeAmt * Settings.Shake * .14f;
            shakeOff = new Vector3(Mathf.PerlinNoise(Time.time * 25, 0) - .5f, Mathf.PerlinNoise(0, Time.time * 25) - .5f, 0) * s;
            float b = 0, sway = 0, lean = 0;
            if (Settings.Bob)
            {
                b = Mathf.Sin(bob * 2) * .035f * bobAmt;
                sway = Mathf.Cos(bob) * .02f * bobAmt;
                lean = -In.Move.x * Mathf.Clamp01(Pace / 5) * .9f;
            }
            tilt = Mathf.Lerp(tilt, lean, 1 - Mathf.Exp(-dt * 7));
            lag = Mathf.Clamp(lag, -.6f, .6f) * Mathf.Exp(-dt * 13);
            // a stiff spring, stepped finely enough to stay calm on a slow frame
            for (float t = Mathf.Min(dt, .1f); t > 0; t -= .008f)
            {
                float h = Mathf.Min(t, .008f);
                dipV += (-dip * 190 - dipV * 21) * h;
                dip += dipV * h;
            }
            punch = Mathf.Lerp(punch, 0, 1 - Mathf.Exp(-dt * 16));
            cam.transform.localPosition = new Vector3(sway, b + dip, 0) + shakeOff;
            cam.transform.position += Vector3.up * lag;
            cam.transform.localRotation = Quaternion.Euler(-dip * 9 - punch, 0, tilt);
            float fov = Settings.Fov + (In.Sprint && Pace > 4 ? 6 : 0) + (Flying ? 5 : 0) + Mathf.InverseLerp(9, 40, -vel.y) * 10;
            cam.fieldOfView = Mathf.Lerp(cam.fieldOfView, fov, 1 - Mathf.Exp(-dt * 6));
            // With your nose to a wall the lamps would bleach it white, so they dim as you lean in. The rock you're looking at
            // stays as bright as it was from a step back.
            float gap = Physics.Raycast(cam.transform.position, cam.transform.forward, out var ahead, LampStep, Game.I.GroundMask, QueryTriggerInteraction.Ignore) ? ahead.distance : LampStep;
            near = Mathf.Lerp(near, Mathf.Clamp(gap / LampStep, .15f, 1), 1 - Mathf.Exp(-dt * 9));
            if (lantern)
            {
                float r = Stats.Light;
                lantern.range = r;
                lantern.intensity = Mathf.Lerp(0, 2.4f, Mathf.InverseLerp(1.5f, 6, Depth)) * LampDim;
                lantern.enabled = lantern.intensity > .01f;
            }
        }
    }
}
