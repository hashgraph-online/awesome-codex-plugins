// Loaded only by source.ts using PowerShell's Add-Type. Open each
// component relative to the previous handle. Never resolve a user-supplied
// multi-component path through a junction, even during a directory swap.
export const windowsReader = String.raw`
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using Microsoft.Win32.SafeHandles;

public static class ProjectWav {
    [StructLayout(LayoutKind.Sequential, Pack = 4)]
    struct Info {
        public FileAttributes Attributes;
        public long Created, Accessed, Modified;
        public uint Volume, SizeHigh, Size, Links, IndexHigh, IndexLow;
        public string Id {
            get {
                ulong index = ((ulong)IndexHigh << 32) | IndexLow;
                Check(index != 0 && Created != 0);
                // Match Node's bigint dev, ino and Unix birthtimeNs.
                return Volume + ":" + index + ":" + ((Created - 116444736000000000L) * 100L);
            }
        }
    }
    [StructLayout(LayoutKind.Sequential)]
    struct UnicodeName {
        public ushort Length, MaximumLength;
        public IntPtr Buffer;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct ObjectAttributes {
        public int Length;
        public IntPtr Directory, Name;
        public uint Attributes;
        public IntPtr Security, Quality;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct IoStatus { public IntPtr Status, Information; }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    static extern SafeFileHandle CreateFile(string path, uint access, FileShare share, IntPtr security,
        FileMode mode, uint flags, IntPtr template);
    [DllImport("ntdll.dll")]
    static extern int NtOpenFile(out SafeFileHandle handle, uint access, ref ObjectAttributes attributes,
        out IoStatus status, FileShare share, uint options);
    [DllImport("kernel32.dll")]
    static extern bool GetFileInformationByHandle(SafeFileHandle handle, out Info info);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    static extern uint GetFinalPathNameByHandle(SafeFileHandle handle, StringBuilder path, int size, uint flags);

    const uint ReadDirectory = 0x1000a0; // SYNCHRONIZE | FILE_TRAVERSE | FILE_READ_ATTRIBUTES
    const uint ReadFile = 0x100081; // SYNCHRONIZE | FILE_READ_DATA | FILE_READ_ATTRIBUTES
    const uint OpenReparsePoint = 0x00200000;
    const uint BackupSemantics = 0x02000000;
    const uint Synchronous = 0x20, DirectoryFile = 1, NonDirectoryFile = 0x40;
    const uint CaseInsensitive = 0x40;

    static void Check(bool ok) {
        if (!ok) throw new IOException();
    }

    static SafeFileHandle Child(SafeFileHandle parent, string part, bool directory) {
        ushort bytes = checked((ushort)(part.Length * 2));
        UnicodeName name = new UnicodeName { Length = bytes, MaximumLength = bytes };
        ObjectAttributes obj = new ObjectAttributes { Length = Marshal.SizeOf(typeof(ObjectAttributes)),
            Directory = parent.DangerousGetHandle(), Attributes = CaseInsensitive };
        try {
            name.Buffer = Marshal.StringToHGlobalUni(part);
            obj.Name = Marshal.AllocHGlobal(Marshal.SizeOf(typeof(UnicodeName)));
            Marshal.StructureToPtr(name, obj.Name, false);
            IoStatus status;
            SafeFileHandle handle;
            Check(NtOpenFile(out handle, directory ? ReadDirectory : ReadFile, ref obj, out status,
                FileShare.Read, OpenReparsePoint | Synchronous | (directory ? DirectoryFile : NonDirectoryFile)) == 0);
            return handle;
        } finally {
            Marshal.FreeHGlobal(obj.Name);
            Marshal.FreeHGlobal(name.Buffer);
            GC.KeepAlive(parent);
        }
    }

    static Info Inspect(SafeFileHandle handle, string expected, bool directory, bool snapshot = false) {
        Info info;
        Check(GetFileInformationByHandle(handle, out info));
        Check((info.Attributes & FileAttributes.ReparsePoint) == 0);
        Check(((info.Attributes & FileAttributes.Directory) != 0) == directory);
        var actual = new StringBuilder(32768);
        uint count = GetFinalPathNameByHandle(handle, actual, actual.Capacity, 0);
        Check(count > 0 && count < actual.Capacity &&
            String.Equals(actual.ToString(), @"\\?\" + expected, StringComparison.Ordinal));
        if (!directory) Check(info.Links == 1 && info.SizeHigh == 0 &&
            (snapshot ? info.Size > 0 && info.Size <= 2147483648u : info.Size >= 12 && info.Size <= 67108864));
        return info;
    }

    static byte[] ReadBytes(SafeFileHandle handle, string path, uint volume, bool snapshot, string expectedFile) {
        Info before = Inspect(handle, path, false, snapshot);
        Check(before.Volume == volume);
        if (snapshot) {
            Check(before.Id + ":" + before.Size + ":" +
                ((before.Modified - 116444736000000000L) * 100L) == expectedFile);
            Check(before.Size <= 4194304u);
        }
        byte[] data = new byte[before.Size];
        using (var file = new FileStream(handle, FileAccess.Read)) {
            int offset = 0;
            while (offset < data.Length) {
                int n = file.Read(data, offset, data.Length - offset);
                Check(n > 0);
                offset += n;
            }
            Check(file.ReadByte() == -1);
            Info after = Inspect(handle, path, false, snapshot);
            Check(before.Id == after.Id && before.Modified == after.Modified && before.Size == after.Size);
        }
        return data;
    }

    public static void Run(string root, string expectedId, string relative) {
        Capture(root, expectedId, relative, null, null);
    }

    // Only the project library streams large files. A partial stdout stream
    // must be discarded unless PowerShell exits successfully.
    static void Stream(SafeFileHandle handle, string path, uint volume, string expectedFile) {
        Info before = Inspect(handle, path, false, true);
        Check(before.Volume == volume && before.Id + ":" + before.Size + ":" +
            ((before.Modified - 116444736000000000L) * 100L) == expectedFile);
        using (var file = new FileStream(handle, FileAccess.Read)) {
            file.CopyTo(Console.OpenStandardOutput(), 262144);
            Info after = Inspect(handle, path, false, true);
            Check(before.Id == after.Id && before.Modified == after.Modified && before.Size == after.Size &&
                file.Position == before.Size);
        }
    }

    static byte[] Execute(string root, string expectedId, string relative, string inbox, string expectedFile, bool streamOut) {
        var drive = new DriveInfo(root.Substring(0, 3));
        // BY_HANDLE_FILE_INFORMATION's 64-bit file ID is insufficient on ReFS.
        Check(drive.DriveType == DriveType.Fixed && drive.DriveFormat == "NTFS");
        var chain = new Stack<SafeFileHandle>();
        try {
            string path = drive.Name;
            chain.Push(CreateFile(path, ReadDirectory, FileShare.Read, IntPtr.Zero, FileMode.Open,
                BackupSemantics | OpenReparsePoint, IntPtr.Zero));
            uint volume = Inspect(chain.Peek(), path, true).Volume;
            foreach (string part in root.Substring(3).Split('\\')) {
                path = Path.Combine(path, part);
                chain.Push(Child(chain.Peek(), part, true));
                Check(Inspect(chain.Peek(), path, true).Volume == volume);
            }
            string id = Inspect(chain.Peek(), root, true).Id;
            if (String.IsNullOrEmpty(relative)) {
                byte[] keyBytes = Encoding.ASCII.GetBytes(id);
                if (streamOut) { Console.OpenStandardOutput().Write(keyBytes, 0, keyBytes.Length); return null; }
                return keyBytes;
            }

            Check(id == expectedId);
            if (!String.IsNullOrEmpty(expectedFile)) {
                if (!String.IsNullOrEmpty(inbox)) {
                    path = Path.Combine(path, "CAM-Inbox");
                    chain.Push(Child(chain.Peek(), "CAM-Inbox", true));
                    Check(Inspect(chain.Peek(), path, true).Id == inbox);
                }
                using (var capture = Child(chain.Peek(), relative, false)) {
                    if (streamOut) { Stream(capture, Path.Combine(path, relative), volume, expectedFile); return null; }
                    return ReadBytes(capture, Path.Combine(path, relative), volume, true, expectedFile);
                }
            }
            string[] parts = relative.Split('\\');
            for (int i = 0; i < parts.Length - 1; ++i) {
                path = Path.Combine(path, parts[i]);
                chain.Push(Child(chain.Peek(), parts[i], true));
                Check(Inspect(chain.Peek(), path, true).Volume == volume);
            }
            using (var file = Child(chain.Peek(), parts[parts.Length - 1], false)) {
                byte[] bytes = ReadBytes(file, Path.Combine(root, relative), volume, false, null);
                if (streamOut) { Console.OpenStandardOutput().Write(bytes, 0, bytes.Length); return null; }
                return bytes;
            }
        } finally {
            while (chain.Count > 0) chain.Pop().Dispose();
        }
    }

    public static void Capture(string root, string expectedId, string relative, string inbox, string expectedFile) {
        Execute(root, expectedId, relative, inbox, expectedFile, true);
    }

    static string Decode(string token) {
        return token == "-" ? null : Encoding.UTF8.GetString(Convert.FromBase64String(token));
    }

    // Reuse the compiled in-memory class across requests. Every request opens fresh
    // handles from the volume root and releases them in finally.
    public static void Loop() {
        var reader = new StreamReader(Console.OpenStandardInput(), Encoding.ASCII);
        var output = Console.OpenStandardOutput();
        var header = new byte[5];
        string line;
        while ((line = reader.ReadLine()) != null) {
            if (line.Length == 0) continue;
            byte[] payload = null;
            bool ok = false;
            try {
                string[] f = line.Split(' ');
                Check(f.Length == 5);
                payload = Execute(Decode(f[0]), Decode(f[1]), Decode(f[2]), Decode(f[3]), Decode(f[4]), false);
                ok = payload != null;
            } catch {
                ok = false;
            }
            header[0] = ok ? (byte)1 : (byte)0;
            uint len = ok ? (uint)payload.Length : 0u;
            header[1] = (byte)(len & 0xff);
            header[2] = (byte)((len >> 8) & 0xff);
            header[3] = (byte)((len >> 16) & 0xff);
            header[4] = (byte)((len >> 24) & 0xff);
            output.Write(header, 0, 5);
            if (ok && payload.Length > 0) output.Write(payload, 0, payload.Length);
            output.Flush();
        }
    }
}
`;
