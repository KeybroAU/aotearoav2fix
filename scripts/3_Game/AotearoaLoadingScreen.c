// Custom Aotearoa loading backgrounds. DayZ 1.30 layouts still draw
// Gui/textures/loading_screens/loading_screen_3_co.edds through imageTexture,
// and loading.layout also applies loading_screen_3_mask. LoadImageFile only
// fills image slot 0, so the vanilla image stays on top unless slot 0 is
// made the active image. An empty mask name logs Bad texture name and blanks the image.
string AotearoaLoadingBackground()
{
	int index = Math.RandomInt(0, 2);
	if (index == 0)
		return "maps/aotearoa/data/branding/loading_1_co.paa";
	return "maps/aotearoa/data/branding/loading_2_co.paa";
}

void AotearoaApplyLoadingBackground(ImageWidget widget, string path)
{
	if (!widget)
		return;
	widget.LoadMaskTexture("maps/aotearoa/data/branding/loading_full_mask.paa");
	widget.LoadImageFile(0, path);
	widget.SetImage(0);
	widget.SetMaskProgress(1.0);
}

modded class LoadingScreen
{
	protected bool m_AotearoaBackgroundSet;
	protected string m_AotearoaBackground;

	protected void ApplyAotearoaBackground()
	{
		if (!m_AotearoaBackgroundSet)
		{
			m_AotearoaBackground = AotearoaLoadingBackground();
			m_AotearoaBackgroundSet = true;
		}
		AotearoaApplyLoadingBackground(m_ImageWidgetBackground, m_AotearoaBackground);
		if (m_ImageBackground && m_ImageBackground != m_ImageWidgetBackground)
			AotearoaApplyLoadingBackground(m_ImageBackground, m_AotearoaBackground);
	}

	override void Show()
	{
		if (g_Game && g_Game.IsDedicatedServer())
		{
			super.Show();
			return;
		}
		ApplyAotearoaBackground();
		super.Show();
		ApplyAotearoaBackground();
	}

	override void ShowEx(DayZGame game)
	{
		super.ShowEx(game);
		if (g_Game && g_Game.IsDedicatedServer())
			return;
		ApplyAotearoaBackground();
	}

	override void OnUpdate(float timeslice)
	{
		super.OnUpdate(timeslice);
		if (g_Game && g_Game.IsDedicatedServer())
			return;
		if (m_WidgetRoot && m_WidgetRoot.IsVisible())
			ApplyAotearoaBackground();
	}
};

modded class LoginQueueBase
{
	protected void ApplyAotearoaLoginBackground()
	{
		if (!layoutRoot || !g_Game || g_Game.IsDedicatedServer())
			return;
		ImageWidget background = ImageWidget.Cast(layoutRoot.FindAnyWidget("Background"));
		AotearoaApplyLoadingBackground(background, AotearoaLoadingBackground());
	}

	override Widget Init()
	{
		Widget root = super.Init();
		ApplyAotearoaLoginBackground();
		return root;
	}

	override void Show()
	{
		super.Show();
		ApplyAotearoaLoginBackground();
	}
};

modded class LoginTimeBase
{
	protected void ApplyAotearoaLoginBackground()
	{
		if (!layoutRoot || !g_Game || g_Game.IsDedicatedServer())
			return;
		ImageWidget background = ImageWidget.Cast(layoutRoot.FindAnyWidget("Background"));
		AotearoaApplyLoadingBackground(background, AotearoaLoadingBackground());
	}

	override Widget Init()
	{
		Widget root = super.Init();
		ApplyAotearoaLoginBackground();
		return root;
	}

	override void Show()
	{
		super.Show();
		ApplyAotearoaLoginBackground();
	}
};
