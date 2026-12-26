// Loomflow.exe: starts the engine without a console window, opens the browser, and stays next to the clock.
//   Loomflow.exe                start Loomflow, or open it if it is already running
//   Loomflow.exe --background   start it without opening the browser, for use at sign-in
//   Loomflow.exe --quit         stop the running Loomflow and wait until it has stopped
// Built by build.ps1 with the compiler that is part of Windows, so this is C# 5.
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Loomflow")]
[assembly: AssemblyProduct("Loomflow")]

static class Program
{
    const string RunningName = "Local\\Loomflow.Running", OpenName = "Local\\Loomflow.Open", QuitName = "Local\\Loomflow.Quit";

    [DllImport("user32.dll")]
    static extern bool SetProcessDPIAware();

    [STAThread]
    static int Main(string[] args)
    {
        if (args.Contains("--quit")) return QuitRunning();
        bool background = args.Contains("--background"), first;
        using (var running = new Mutex(true, RunningName, out first))
        using (var open = new EventWaitHandle(false, EventResetMode.AutoReset, OpenName))
        using (var quit = new EventWaitHandle(false, EventResetMode.AutoReset, QuitName))
        {
            if (!first)
            {
                if (!background) open.Set();
                return 0;
            }
            SetProcessDPIAware();
            Application.EnableVisualStyles();
            using (var app = new LoomflowApp(open, quit, background))
            {
                Application.Run(app);
                return app.Failed ? 1 : 0;
            }
        }
    }

    static int QuitRunning()
    {
        EventWaitHandle quit;
        if (!EventWaitHandle.TryOpenExisting(QuitName, out quit)) return 0;
        using (quit) quit.Set();
        for (int i = 0; i < 100; i++)
        {
            Mutex running;
            if (!Mutex.TryOpenExisting(RunningName, out running)) return 0;
            running.Dispose();
            Thread.Sleep(200);
        }
        return 1;
    }
}

class LoomflowApp : ApplicationContext
{
    public bool Failed;

    readonly EventWaitHandle open, quit;
    readonly System.Windows.Forms.Timer timer = new System.Windows.Forms.Timer { Interval = 250 };
    readonly NotifyIcon tray = new NotifyIcon();
    readonly string dataDir, address;
    readonly int port;
    readonly bool background;
    readonly Job job = new Job();
    Form splash;
    Process engine;
    volatile bool ready;
    bool started, closing;

    public LoomflowApp(EventWaitHandle open, EventWaitHandle quit, bool background)
    {
        this.open = open;
        this.quit = quit;
        this.background = background;
        string chosen = Environment.GetEnvironmentVariable("LOOMFLOW_DATA_DIR");
        dataDir = string.IsNullOrWhiteSpace(chosen)
            ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Loomflow")
            : Path.GetFullPath(chosen);
        port = FreePort();
        address = "http://localhost:" + port;

        var menu = new ContextMenuStrip();
        menu.Items.Add("Open Loomflow", null, delegate { if (started) Show(address); });
        menu.Items.Add("Open my files", null, delegate { Show(dataDir); });
        menu.Items.Add("Show the log", null, delegate { Show(LogPath); });
        menu.Items.Add(new ToolStripSeparator());
        menu.Items.Add("Quit Loomflow", null, delegate { Stop(); });
        menu.Items[0].Font = new Font(menu.Font, FontStyle.Bold);
        tray.Icon = LoadIcon(SystemInformation.SmallIconSize.Width);
        tray.Text = "Loomflow is starting";
        tray.ContextMenuStrip = menu;
        tray.MouseClick += delegate(object s, MouseEventArgs e) { if (e.Button == MouseButtons.Left && started) Show(address); };
        tray.Visible = true;

        if (!background)
        {
            splash = MakeSplash();
            splash.Show();
        }
        timer.Tick += delegate { Tick(); };
        timer.Start();
        try
        {
            Directory.CreateDirectory(dataDir);
            StartEngine();
        }
        catch (Exception error)
        {
            // Shown from the timer, because the message loop is not running yet.
            startError = error.Message;
        }
    }

    string startError;

    string LogPath { get { return Path.Combine(dataDir, "loomflow.log"); } }

    static int FreePort()
    {
        int wanted;
        if (!int.TryParse(Environment.GetEnvironmentVariable("PORT"), out wanted) || wanted < 1 || wanted > 65535) wanted = 8000;
        for (int number = wanted; number < Math.Min(wanted + 200, 65536); number++)
        {
            var listener = new TcpListener(IPAddress.Loopback, number) { ExclusiveAddressUse = true };
            try { listener.Start(); return number; }
            catch (SocketException) { }
            finally { listener.Stop(); }
        }
        return wanted;
    }

    void StartEngine()
    {
        string here = AppDomain.CurrentDomain.BaseDirectory;
        string backend = Path.Combine(here, "app", "backend");
        var info = new ProcessStartInfo(Path.Combine(here, "python", "python.exe"), "-s desktop.py")
        {
            WorkingDirectory = backend,
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardInput = true,
        };
        info.EnvironmentVariables["PORT"] = port.ToString();
        info.EnvironmentVariables["LOOMFLOW_DATA_DIR"] = dataDir;
        // Another Python on this computer must not mix its packages into this one.
        info.EnvironmentVariables["PYTHONNOUSERSITE"] = "1";
        info.EnvironmentVariables.Remove("PYTHONHOME");
        info.EnvironmentVariables.Remove("PYTHONPATH");
        engine = Process.Start(info);
        job.Add(engine);
        new Thread(WaitUntilReady) { IsBackground = true }.Start();
    }

    void WaitUntilReady()
    {
        while (!ready && !closing)
        {
            try
            {
                var request = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:" + port + "/api/health");
                request.Proxy = null;
                request.Timeout = 2000;
                using (request.GetResponse()) ready = true;
            }
            catch (WebException) { Thread.Sleep(200); }
        }
    }

    void Tick()
    {
        if (closing) return;
        if (startError != null) { Fail(startError); return; }
        if (quit.WaitOne(0)) { Stop(); return; }
        if (engine.HasExited) { Fail(LogTail()); return; }
        if (ready && !started)
        {
            started = true;
            tray.Text = "Loomflow is running";
            CloseSplash();
            if (!background)
            {
                Show(address);
                tray.ShowBalloonTip(5000, "Loomflow is running", "It stays here, next to the clock. Right-click the icon to quit.", ToolTipIcon.None);
            }
        }
        if (started && open.WaitOne(0)) Show(address);
    }

    void Fail(string reason)
    {
        Failed = closing = true;
        timer.Stop();
        CloseSplash();
        MessageBox.Show((started ? "Loomflow stopped unexpectedly." : "Loomflow could not start.") + "\n\n" + reason + "\n\nThe full log is in " + LogPath,
            "Loomflow", MessageBoxButtons.OK, MessageBoxIcon.Error);
        ExitThread();
    }

    string LogTail()
    {
        try
        {
            using (var file = new FileStream(LogPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
            using (var reader = new StreamReader(file, Encoding.UTF8))
            {
                var lines = reader.ReadToEnd().Split('\n').Where(l => l.Trim() != "").ToArray();
                return string.Join("\n", lines.Skip(Math.Max(0, lines.Length - 6)));
            }
        }
        catch (IOException) { return "The engine ended with code " + engine.ExitCode + "."; }
    }

    void Stop()
    {
        if (closing) return;
        closing = true;
        timer.Stop();
        CloseSplash();
        tray.Visible = false;
        if (engine != null)
        {
            // Closing its input asks the engine to stop. Closing the job ends it, and anything it started, if it does not.
            try { engine.StandardInput.Close(); } catch (IOException) { }
            engine.WaitForExit(8000);
        }
        ExitThread();
    }

    static void Show(string target)
    {
        try { Process.Start(target); }
        catch (Exception error) { MessageBox.Show("Could not open " + target + "\n\n" + error.Message, "Loomflow", MessageBoxButtons.OK, MessageBoxIcon.Warning); }
    }

    static Icon LoadIcon(int size)
    {
        using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("loomflow.ico"))
            return new Icon(stream, size, size);
    }

    static Form MakeSplash()
    {
        float scale;
        using (var screen = Graphics.FromHwnd(IntPtr.Zero)) scale = screen.DpiX / 96f;
        Func<int, int> px = n => (int)(n * scale);
        var form = new Form
        {
            FormBorderStyle = FormBorderStyle.None,
            StartPosition = FormStartPosition.CenterScreen,
            ClientSize = new Size(px(360), px(190)),
            BackColor = Color.White,
            Text = "Loomflow",
            Icon = LoadIcon(px(32)),
        };
        var icon = LoadIcon(px(64));
        form.Paint += delegate(object s, PaintEventArgs e)
        {
            using (var border = new Pen(Color.FromArgb(203, 213, 225))) e.Graphics.DrawRectangle(border, 0, 0, form.ClientSize.Width - 1, form.ClientSize.Height - 1);
            e.Graphics.DrawIcon(icon, new Rectangle((form.ClientSize.Width - px(64)) / 2, px(28), px(64), px(64)));
        };
        form.Controls.Add(new Label
        {
            Text = "Starting Loomflow",
            Font = new Font("Segoe UI", 11f),
            ForeColor = Color.FromArgb(30, 41, 59),
            TextAlign = ContentAlignment.MiddleCenter,
            Bounds = new Rectangle(px(10), px(104), px(340), px(28)),
        });
        form.Controls.Add(new Label
        {
            Text = "The first start takes a little longer.",
            Font = new Font("Segoe UI", 9f),
            ForeColor = Color.FromArgb(100, 116, 139),
            TextAlign = ContentAlignment.MiddleCenter,
            Bounds = new Rectangle(px(10), px(134), px(340), px(24)),
        });
        return form;
    }

    void CloseSplash()
    {
        if (splash == null) return;
        splash.Dispose();
        splash = null;
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            timer.Dispose();
            tray.Dispose();
            job.Dispose();
        }
        base.Dispose(disposing);
    }
}

// Windows ends every program in the job when Loomflow.exe ends, even if Loomflow.exe crashed.
class Job : IDisposable
{
    [StructLayout(LayoutKind.Sequential)]
    struct BasicLimits
    {
        public long PerProcessUserTimeLimit, PerJobUserTimeLimit;
        public uint LimitFlags;
        public UIntPtr MinimumWorkingSetSize, MaximumWorkingSetSize;
        public uint ActiveProcessLimit;
        public UIntPtr Affinity;
        public uint PriorityClass, SchedulingClass;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct ExtendedLimits
    {
        public BasicLimits Basic;
        public ulong ReadOperations, WriteOperations, OtherOperations, ReadBytes, WriteBytes, OtherBytes;
        public UIntPtr ProcessMemoryLimit, JobMemoryLimit, PeakProcessMemoryUsed, PeakJobMemoryUsed;
    }

    const int ExtendedLimitInformation = 9;
    const uint KillOnJobClose = 0x2000;

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr CreateJobObject(IntPtr attributes, string name);
    [DllImport("kernel32.dll")]
    static extern bool SetInformationJobObject(IntPtr job, int kind, ref ExtendedLimits limits, int size);
    [DllImport("kernel32.dll")]
    static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
    [DllImport("kernel32.dll")]
    static extern bool CloseHandle(IntPtr handle);

    IntPtr handle = CreateJobObject(IntPtr.Zero, null);

    public Job()
    {
        var limits = new ExtendedLimits();
        limits.Basic.LimitFlags = KillOnJobClose;
        SetInformationJobObject(handle, ExtendedLimitInformation, ref limits, Marshal.SizeOf(typeof(ExtendedLimits)));
    }

    public void Add(Process process) { AssignProcessToJobObject(handle, process.Handle); }

    public void Dispose()
    {
        if (handle != IntPtr.Zero) CloseHandle(handle);
        handle = IntPtr.Zero;
    }
}
